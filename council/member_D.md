# Council Member D: Red-team / skeptic lens

Core risk: the agent commits to a product that matches the words so far but not the final request. Every failure below is one of three kinds: the filter is read from a stale prefix, a negated or corrected value is taken as positive, or a value is matched with no catalogue support.

## 1. Failure modes, detection, defense

| Case | Example | Detection signal | Defense |
|---|---|---|---|
| Late correction | "black... no wait, white" | Correction cue tokens (no, wait, actually, sorry, nahi, nahin, matlab, instead) within a window after a value | Last-assertion-wins for the same slot; never commit on the pre-cue value; reset the slot's search and wait |
| Late modifier | "shoes... actually make it white" | Value arrives after a commit-eligible state with a different slot value | Treat any new slot value as invalidating a prior commit; re-verify against full request |
| Negation | "not Nike", "anything but black" | Negators (not, no, except, without, anything but, bina, nahi) before a value | Put the value in an exclusion set, never in the positive filter; a negated value must never be the commit basis |
| Number span | "under two" then "thousand five hundred" | Budget is still forming: "under two", "two" could be 2, 200, 2000, 2 lakh | Budget is a pending range until the unit or magnitude token arrives; no budget-based commit while the number is open |
| Number words in Hindi | "do hazaar se kam" (under 2000), "ek lakh" | Hindi numerals and magnitude words (hazaar, lakh, sau) | Explicit numeric normaliser with a test table; "se kam" = upper bound, "se zyada" = lower bound |
| Dangling "or" | "black or blue shoes", "black or" (ends) | Trailing "or" or "ya" | Multi-valued slot; do not commit on a single value of a disjunction; search both if cheap |
| Size ambiguity | "9" vs "9.5", UK 9 = US 10, EU 43 | Size token with no system tag; catalogue size scale differs by region | Commit only if the size maps to a single catalogue value; if the catalogue has both UK and US fields, treat the bare size as unknown and wait |
| Colour synonyms | "navy" vs "blue", "maroon" vs "red", "kaala" vs "black" | Colour not in the catalogue's literal set | Map to the catalogue palette explicitly; navy is a subset of blue, so a "navy" shopper is not satisfied by a "light blue" product. Commit only on exact or known-hypernym matches |
| Brand misspelling | "Adidass", "nikee", "Nkie" | Edit distance to catalogue brand list | Fuzzy match with a threshold; a fuzzy brand match must not be a commit basis alone, since a near-miss could be a different real brand |
| Hinglish | "kaale joote", "lal kapde", "sasta" (cheap) | Transliterated colour and category words | Lexicon of Hinglish terms mapped to the English catalogue vocabulary; unknown token = no commit |
| Filter not in the catalogue | "waterproof", "vegan leather", "under 500 with free delivery" | Attribute not a column in catalogue.csv | Do not treat unknown attributes as satisfied; the search can return a product without the attribute, so do not commit until the attribute is verified or the request is explicitly relaxed |
| Quantity / gift phrasing | "2 pairs of socks", "a gift for my dad" | Count tokens; "gift", "for my", "for him" | The buyer may not be the wearer, so size and colour may describe someone else. Do not commit on size for a gift; lower the commit bar on category only |
| Multi-product request | "shirt and jeans", "shoes and a belt" | Coordinator "and", "aur", comma lists | Split into per-category sub-requests; do not commit a product until the category set is fixed |
| Ties | Two products equally match | Top-2 score gap below margin | Never commit on a tie; ask or wait |
| Garbage input | "asdf", "????", emoji only | No token maps to a slot | No search; do not commit |
| STT errors (voice) | "black" heard as "block", "size nine" as "size 9" | Confidence from STT, phonetic near-matches | Use n-best STT output; require agreement between hypotheses for colour and size |
| Ellipsis / incomplete final | "red shoes under" (ends mid-phrase) | Trailing preposition or number cue | Hold commit: the final word may still change the budget or colour |

## 2. Robustness test suite

Build this before tuning anything. Each case is a sequence of prefixes with expected filter state at each step and expected commit point.

- Late corrections and late constraints: 40 cases (corrections of colour, size, brand, category; constraints added after the first commit-eligible prefix)
- Negation: 25 cases (single and double negation, "anything but", Hindi "nahi")
- Number spans and budget: 30 cases (English words, digit, lakh/hazaar, "under/over/between", split across tokens)
- Size: 25 cases (UK/US/EU, half sizes, gifts, "size 9 or 10")
- Colour and brand synonyms: 30 cases (navy/blue, maroon/red, misspellings)
- Hinglish and code-mixed: 30 cases (lexicon coverage plus mixed-order phrases)
- Disjunction and multi-product: 20 cases
- Filter not in catalogue: 15 cases
- Ties, empty results, garbage input: 20 cases
- STT noise (voice demo): 15 cases with simulated n-best lists
- Adversarial live jury phrasings: 30 cases written by someone who has not seen the dev set

Total around 250, which is close to the hidden set size. Keep a held-out split of the dev set that is never used for tuning.

## 3. "Never commit when..." rules

1. A slot value was negated, corrected, or followed by a correction cue in the last 2 tokens.
2. A number is still open (budget unit or magnitude not yet seen).
3. The request contains "or", "ya", "and", or a comma list that has not resolved.
4. Size is bare (no system) and the catalogue has more than one system.
5. The top-2 candidates are within the tie margin, or the search returned zero products.
6. The matched value is a fuzzy brand or colour match, not an exact or curated synonym match.
7. The request is a gift (buyer is not the wearer) and the commit depends on size or colour.
8. The last token is a function word or an incomplete number.
9. An input token is unknown to the lexicon and sits in a filter slot.
10. An early search result for the current prefix has not yet been checked against the full request.

## 4. Critique of naive approaches

- Pure LLM per word: fast to build, but it is non-deterministic and cannot guarantee zero wrong commits. It also tends to overwrite earlier slots on a late correction without tracking the change. Its confidence is not calibrated, and it is expensive per word on a large request set. Use it as a feature extractor, with a deterministic state machine deciding commits.
- Pure keyword parsing: fails on negation ("not Nike" is read as Nike), correction ("no wait, white" keeps black if it is first), Hinglish, and number spans. Keyword parsing is reliable only on the easy prefix of a request, so it commits early and wrongly.
- Fixed confidence threshold: a single threshold cannot cover the cost asymmetry. A wrong commit is heavily penalised while waiting costs only earliness, so the threshold must depend on which slots are filled and on whether those slots are still open. A global threshold will be too high for easy categories and too low for numbers and corrections. Use per-slot, state-dependent rules, and treat the 10 "never commit" rules above as hard gates that override any score.

## 5. Key recommendation

The commit gate must be a conjunction: a calibrated score AND no open-slot or correction flag AND a margin over the runner-up. Score alone is not enough. Measure wrong commits as a separate metric from accuracy, and set the target at zero on the robustness suite before optimising earliness.
