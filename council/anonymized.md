
=================== RESPONSE 1 ===================
# Member proposal: "Gateway-Routed Anticipation" (LLMOps lens)

## 1) Core insight
This is an optimal-stopping problem, not a prompt problem. Each word, decide: COMMIT / SEARCH-EARLY / WAIT. Wrong commits cost far more than lateness, so we commit only when a *calibrated* posterior says P(correct) >= threshold T (tuned on dev so wrong commits = 0 on a held-out fold, then padded with a safety margin). The key trick: the catalogue is tiny and structured, so the best "confidence" is not LLM self-report but *search-space collapse*: after applying predicted filters, how many products remain, and does the top candidate dominate? If the candidate set has 1 item (or the remaining items are indistinguishable on unspecified attributes AND the target is defined as any-of), commit. Per-word cost must be near zero, so LLMs run rarely, behind a cascade.

## 2) Architecture (gateway-style cascade)
Per incoming word w_t, state S_t = {filter beliefs, candidate set, history}.
- L0 Rules/lexicon (<1 ms, free): trie/regex for colours, sizes, brands (fuzzy, Hinglish transliteration: "kala", "safed", "chhota"), price patterns ("under 2k", "below 500"), category synonyms. Correction detector: markers ("no wait", "actually", "sorry", "I mean", "nahi") -> overwrite the slot named by the next entity, drop the old value, and force a confidence reset (never commit within 1 word of a correction; this protects the wrong-commit metric).
- L1 Small model (~5-15 ms, self-hosted, ~free): distilled slot-belief tagger (small BERT/DistilBERT or a gradient-boosted model on lexicon features) trained on dev.jsonl with synthetic augmentation (prefix truncation, injected corrections, late constraints, Hinglish). Outputs per-slot distributions over values. Calibrated by temperature scaling/isotonic on dev.
- L2 Big LLM (300-800 ms, small/fast hosted model, called only when L0/L1 disagree, entropy is high on a slot, or a correction/negation is ambiguous e.g. "not red", "no wait"): structured-output JSON slot repair. Target <8% of words.
- Search planner: run search when slot beliefs change materially AND the expected information gain justifies it (budget B wasted searches/request, tunable knob = the stretch goal). Searches are speculative: top-K filter hypotheses (K<=2) in parallel.
- Commit policy: commit iff (a) P(top candidate) >= T, (b) no pending correction marker, (c) the early-search result is re-verified against current filters (the "checked against full request" requirement: a commit-time verifier re-runs the deterministic filter check on the latest state), and (d) late constraints cannot flip the answer: if remaining unmentioned slots would still split the candidate set, wait. Final answer at end-of-request is always verified against full text (fallback = baseline behaviour, guaranteeing accuracy >= baseline).
- Gateway layer (TrueFoundry-style): all model calls go through one routing gateway with per-route budgets, timeouts (hard 150 ms on L2 with fallback to L1 result), retries, fallbacks, and semantic/exact cache.
- Caching/dedup: key = hash(normalised filter tuple) -> result set. Many prefixes collapse to the same filters, so most searches are cache hits; also dedup identical in-flight searches. LLM cache keyed on (prefix text normalised).
- Observability: every word emits a trace (word, layer used, slot beliefs, confidence, action, latency, cost credits). Replay dashboard: scrub a request word by word, see belief bars, candidate-set size curve, commit point, which layer fired; aggregate panels: earliness histogram, wrong-commit count, wasted searches/request, cascade hit rates, p50/p95 latency, cost per 1k requests; one-click "replay with threshold T'" (offline replay on logged traces gives the full earliness/risk Pareto curve).

## 3) Rezolve integration (load-bearing)
- Semantic product search: the speculative early-search engine. Lexical search fails on partial/vague prefixes ("something warm for winter"); semantic search gives a ranked list with scores. We use its top-1/top-2 score margin as a second confidence feature fused with our filter-collapse signal, and for category inference when the L0/L1 slots are empty. Local search.py is the cheap exact-filter verifier; Rezolve semantic is the recall layer. Credit-metered, so it sits behind the cache and the wasted-search budget (this is exactly why the budget knob matters).
- Managed knowledge retrieval: load catalogue.csv into the KB; used for brand/category alias grounding and for resolving unknown tokens (new brand spellings, Hinglish product terms) at L2 instead of stuffing the catalogue into prompts.
- Conversational product finder: used as the commit-or-wait oracle only on borderline cases (confidence within a band below T): one call asks the finder to confirm the top candidate given the current text; agreement raises confidence, disagreement forces WAIT. Reported as ablation: with/without finder.
- Live transcription (stretch): WebSocket words feed the same per-word loop; partial-hypothesis revisions from STT map naturally onto our correction handling.
Each is ablated in the note so the judges see value, not a checkbox.

## 4) Cost & latency (assumptions: avg 9 words/request; ~1000-SKU catalogue; small hosted LLM ~$0.25/M in, $1/M out; prompt ~300 tokens in, 60 out; Rezolve search credit assumed ~$0.002/call, to be confirmed)
- Per request: 9 words x (L0 + L1) ~ 0 marginal cost. L2 on ~8% of words = 0.7 calls/request ~ $0.0002. Rezolve semantic searches: ~3.5 raw, cache hit ~50% -> ~1.8 paid ~ $0.0036 (dominant cost; budget knob caps it). Finder borderline calls ~0.3 ~ $0.0006.
- Total ~ $0.004-0.005/request ~ **$4-5 per 1,000 requests** (vs naive LLM-per-word, 9 x ~$0.0004 plus search per word = ~$25+). Optional note: a larger model per word would cost ~10-30x.
- Latency per word: L0+L1 ~10-20 ms; cached search ~2 ms; local verify ~5 ms; semantic search ~120-250 ms (async, overlapped with the next word's arrival, human typing ~300+ ms/word, speech ~400 ms/word); L2 ~400 ms capped. Decision p95 per word within ~250 ms on the critical path; budget table shown per stage. Numbers will be measured, not guessed, in finals.

## 5) Scale story (millions of SKUs)
Same cascade, but L0 slot values come from the catalogue-derived facet dictionaries (auto-built per tenant); candidate-set collapse is computed on inverted facet indexes (bitmaps, O(1) counts) rather than scans; Rezolve semantic search/KB (ANN) handles recall at scale; cache hit rate rises with traffic since filter tuples are heavy-tailed; L1 retrained per tenant weekly from logged traces (the observability data is the training flywheel); gateway enforces per-tenant credit budgets and shadow-routes new models. Cost stays sublinear in SKUs because LLM calls depend on utterance ambiguity, not catalogue size. Shadow/offline replay lets a retailer pick its own risk-vs-earliness threshold.

## 6) 8-day plan (4 people)
- P1 (Modeling/policy): day 1 baseline + evaluate harness + study data/target definition; d2-4 L1 tagger + calibration + synthetic augmentation; d5-6 commit policy and threshold sweep to zero wrong commits on CV; d7 ablations.
- P2 (Rules/robustness): d1-3 lexicon, price/size parsers, Hinglish transliteration; d3-5 correction and late-constraint handler plus an adversarial test set (200 synthetic cases); d6 jury-style stress tests.
- P3 (Infra/gateway/Rezolve): d1 get Rezolve credits/API running; d2-4 gateway, cache, dedup, budget knob, async search; d5 finder + KB integration; d6 latency/cost measurement harness.
- P4 (Observability/product/docs): d1-2 trace schema; d3-5 replay dashboard (threshold slider); d5 architecture note + abstract; d6-7 3-min video, repo cleanup, outputs on dev; d8 buffer/submission (target to submit d7).
Daily sync; freeze features on d6; end-to-end run of evaluate.py by day 3 so there is always a submittable system.

## 7) Demo (finals)
1. Live word-by-word typing (and voice if STT works) with the dashboard open: the belief bars and shrinking candidate set, commit lights up at word 3 of 8.
2. Jury types a correction ("black — no wait, white") and a late constraint: show the system refuse to commit, then commit correctly; replay trace shows why.
3. Slide: the earliness vs wrong-commit Pareto curve with threshold slider live-replayed on the 300 logged traces; the wasted-search knob.
4. Cost/latency slide with measured numbers (per-stage p50/p95, $/1k requests, cascade hit rates), plus the Rezolve ablation table.
5. Q&A backup: the scale slide and the "what breaks" list (distribution shift, unseen brands -> L2 fallback).
Risks: target definition unknown until the kit is seen; revise thresholds then. Rezolve credit cost per call is an assumption to verify on day 1.

=================== RESPONSE 2 ===================
# Council Member: Red-team / skeptic lens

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

=================== RESPONSE 3 ===================
# Council Member: ML / Algorithms lead proposal

## 1) Core insight
The target is a catalogue product that satisfies the final filters. If the constraints parsed so far are true constraints of the final request, and only **one** catalogue product satisfies them, that product must be the target. This holds whatever words come later, because extra constraints can only narrow the set. So committing can be decided by **logic over a closed world of about 1,000 items**, not by a fuzzy "confidence" score. Only three things can still make a commit wrong after uniqueness:
1. **Parse error.** A word was mapped to the wrong slot or value.
2. **Pending value.** The value isn't finished yet: "under two" may become "two thousand", "Under" may be the brand Under Armour, "rose" may become "rose gold", and "2000" may be followed by Hindi "se kam".
3. **Non-monotone edit.** A correction ("black, no wait, white") or a negation.

So the commit rule is **hypothesis-robust uniqueness**. We keep every live parse hypothesis, including every way an unfinished span could complete. We commit only when **all** of them lead to the **same** single product. We don't wait for an ambiguity to resolve if it can't change the answer. Example: "under two" could mean ₹2, ₹200–299 or ₹2,000–2,999, but if every reading leaves the same one product, commit now.

## 2) Architecture (per incoming word)
1. **Incremental tokenizer and lexicon matcher.** It uses a trie built from all catalogue values (category, colour, size, brand), plus synonyms, plurals and Hindi tokens (laal, kaala, joote, hazaar, se kam/tak). It marks a token **open** if it is a strict prefix of a longer value or phrase.
2. **Hypothesis lattice.** It keeps a small beam (≤ 32) of slot assignments. Number spans are stored as **interval sets** (a union of every possible completion) until a closing token arrives: a non-number word, a currency word, or end of request. Operators are attached on either side, because Hindi puts the operator after the number.
3. **Correction / negation layer.** It detects cue words ("no", "wait", "actually", "sorry", "make it", "instead", "I mean", "nahi", "matlab") and handles **same-slot override**, exclusion constraints ("not black"), and marking a slot *unstable*.
4. **Candidate engine.** It filters an in-memory catalogue index (bitsets per slot value) for each hypothesis. This takes microseconds, costs no credits, and is not a "search" unless the evaluator counts it as one (check this first).
5. **Feature vector → commit classifier** (§3).
6. **Search scheduler** (§5). Fallback for unknown words: Rezolve semantic search maps them to slot values.

The benchmark path is fully deterministic: no LLM on the critical path. An LLM (small, cached) is used only offline, to grow the lexicon and generate stress data.

## 3) Commit policy (precise)
At word t, commit product p iff **all** of these hold:
- **(H) Hard gate.** Every live hypothesis h in the beam has C(h) = {p}. No token is open, no number span is unclosed, and no operator is dangling.
- **(S) Stability gate.** At least w words have passed since the last correction cue, or since the slot that made the set unique was filled. Unless the request has ended, w ≥ w_min, with w learned from dev (the "black — no wait" pattern says corrections come within 1–3 words of the value they fix).
- **(R) Risk gate.** A learned classifier (gradient boosting, monotone constraints) estimates P(wrong | features) ≤ τ. Features: beam size, how many hypotheses disagree, parser margin, slots filled, words since last change, position in the request, correction seen, code-mixed flag, OOV count, and whether a Rezolve verifier agrees.

If the full filters often match several products (check this first), we learn the tie-break rule from dev (cheapest, best-ranked by search.py, or lowest id). Then (H) becomes "the top-ranked product is the same under every hypothesis, and no likely extra constraint would exclude it". Filling all slots makes this safe.

**Calibration with a statistical guarantee.** With 300 dev requests, zero observed wrong commits only bounds the true rate at about 1% (95% confidence, "rule of three"). We tune (w, τ, beam pruning) with **Learn-then-Test risk control**. We search over a grid ordered from most to least conservative, use Clopper–Pearson upper bounds on the wrong-commit rate, and stop at the first setting that fails. That gives the earliest policy with UCB(wrong-commit rate) ≤ ε at confidence 1−δ. The stated aim is about 0 wrong commits on the hidden 300, with **accuracy ≥ baseline guaranteed by construction**: if we never commit early, we commit at the end exactly as the baseline does.

The threshold is also tied to the scoring rule. Commit when P(wrong)·Penalty < expected earliness gained from committing now versus at the next safe point. Because the wrong-commit penalty is heavy, τ ends up near 0, and (H) does most of the work.

## 4) Corrections & late constraints
- **Same-slot replacement.** The new value overrides the old one, and the old value is kept as a negative constraint ("white, not black").
- **New slot added late.** This only narrows the candidate set, so it is safe by monotonicity, *provided* the earlier set was truly unique.
- **Gate (S) blocks a commit while a correction is likely.** The hazard model is P(correction in the next k words | features), fitted on dev plus synthetic data.
- **If the protocol allows revision** ("early search … checked against the full request before an answer is final"), keep a *provisional* answer and re-check it at every word. We finalise at the earliest t where (H)+(S)+(R) hold, and always re-validate at the end. If commits can't be undone, the same gates are used for the irrevocable commit.
- **Stress set.** We synthesise about 10k requests from catalogue rows using dev templates: corrections, negations, late budget, code-mixing, number words, brand/word collisions. This data is for testing the parser and estimating hazards only. Calibration stays on dev, using cross-validation.

## 5) Search budgeting & Rezolve usage
- A search runs only when the **canonical constraint tuple changes** and the result could change the decision (value of information). Results are cached by tuple. A tunable budget B per request (the stretch goal) gives a Pareto curve of earliness against searches, which we report.
- Count a search as "useful" only if it changes the candidate set, the ranking, or the commit decision. Skip searches whose tuple is a superset of one that already returned a single result.
- **Rezolve Semantic Search:** (a) used offline to map catalogue vocabulary to synonyms and Hindi terms, with results cached, so runtime credits are about zero; (b) used at runtime only for unknown tokens that probably fill a slot.
- **Rezolve Conversational Product Finder:** used as an **independent commit verifier**, at most one call per request, made at the moment (H) first fires. If it disagrees, the commit is vetoed (a second opinion that lowers wrong commits). Its agree/disagree answer is also a feature for (R).
- **Managed Knowledge Retrieval:** holds the catalogue for the demo and for jury questions. Live transcription is for the voice stretch goal, where word-by-word streaming fits our pipeline directly.

## 6) Biggest risks + mitigations
| Risk | Mitigation |
|---|---|
| Overfitting 300 dev requests; hidden set phrased differently | Use a lexicon/grammar, not memorised patterns. Cross-validate. Use a conservative ε. Test on synthetic held-out templates. |
| Metric semantics unknown (earliness formula, revocability, what counts as a search) | Read evaluate.py first, and keep policy settings configurable. |
| Several products match the full filters | Learn the tie-break rule. Add a slot-saturation requirement. |
| Value collisions (brand "Under …", colour "orange"/"rose", "extra"+"large") | Open-token marking + the hypothesis beam + an automated audit of collisions in the catalogue. |
| Rezolve latency or credits | Not on the critical path, with local fallback. The verifier only vetoes, so an outage just makes us more conservative. |
| LLM nondeterminism | None at runtime in benchmark mode. |

## 7) First moves once the starter kit lands (day 1)
1. Read evaluate.py and pin down: the earliness formula, the wrong-commit penalty, whether a commit can be revised, what counts as a search or a wasted search, and the accuracy definition.
2. **Oracle analysis on dev.** Feed the gold filters revealed so far into the catalogue and find t* = the first word where the true candidate set becomes {target}. This is the *ceiling* on earliness. Also measure |C_full| and the tie-break rule.
3. **Catalogue ambiguity audit.** Find prefix values, multi-word values, words shared between slots, and duplicate filter tuples.
4. Build the trie parser + interval budgets + beam. Measure our commit point t against t*, and wrong commits, on dev.
5. Fit the hazard model and run LTT calibration. Produce the Pareto plot (earliness, wrong commits, searches) for the 1-page note.

**Innovation hook:** a *certified anticipatory commit*. We commit only when every way the unfinished request could still end points to the same product, and the commit threshold is set with a statistical guarantee on the wrong-commit rate (Learn-then-Test). The pitch line: "We commit only when we can prove it, and we put a number on how often we can be wrong."

=================== RESPONSE 4 ===================
# Council Member — Strategy & Narrative

## 1. Concept
**Name:** **Anumaan** (Hindi: "informed guess"). Tagline: *"Speculate early. Commit only when sure."*
**One-line pitch:** A shopping agent that runs the catalogue search while you are still speaking, like a CPU's speculative execution: it predicts your filters word by word, pre-fetches the answers, throws them away the moment you say "no wait", and commits only when a calibrated stopping rule says it is safe.

**The hook judges will remember:** a live **"belief bar"**. As each word arrives the UI shows (a) predicted filters with confidences, (b) the shrinking candidate set (1,000 → 37 → 4 → 1), (c) a commit gauge that fills toward a threshold, and (d) a red "rollback" flash when a correction lands. Give them one picture: *the moment of commit, three words before the shopper finishes.*

## 2. Framing the technique (honest version)
Rezolve engineers will cut through buzzwords, so every analogy must point at a real mechanism in our code:

| Analogy | What it actually is in our system | Hype risk |
|---|---|---|
| Speculative execution + rollback | Early searches run on the predicted filters. A correction token ("no", "nahi", "actually", "wait") or a contradiction invalidates the affected slot, and we re-search. Committed state is never mutated speculatively. | Low. It is literally this. |
| Branch predictor confidence counter | Each slot (colour, size, ...) has a stability score: how many words it has survived unchanged. Searches fire only when the predicted filter set changes *and* is stable, so we don't waste searches. | Low |
| Optimal stopping / sequential test | Commit when P(top product | words) ≥ τ, AND its margin over #2 is ≥ δ, AND the "more-is-coming" hazard is low (trailing "under", "but", "in", "size", "with"). | Medium. Call it a *threshold policy tuned like a sequential test*, not "we solved optimal stopping". |
| Risk-controlled thresholds | τ is chosen on held-out dev folds so the wrong-commit rate is ~0 with a stated margin (Learn-then-Test / conformal-risk-control style). | Medium. Say "empirically calibrated; bound holds on dev folds", not "guaranteed". |
| Closed-world posterior | With ~1,000 products we can score *every* product exactly: no approximate retrieval needed for the final check. | Low. This is a real edge over "LLM guesses". |

**Substance to stress:** the hard part is not prediction. It is **knowing when you know**. Our contribution is a calibrated commit policy plus a search budget dial, with a measured Pareto curve. That earns marks for both Technical depth (20) and Innovation (15).

## 3. Stretch goals: do / skip (8 days)
- **DO: wasted-search budget knob.** Cheap, it is scored, and it gives us the best slide: an *earliness vs searches-per-request Pareto frontier* with the operating point marked. It also maps straight onto Rezolve credit cost.
- **DO: Hinglish code-mixing.** A small lexicon plus normalisation (kaala/kala→black, "nahi, safed"→correction to white, "₹2k ke andar"→budget ≤2000) and LLM fallback. This is our impact story and it is in the hidden set.
- **PARTIAL: voice.** For Round 1, show only a 15-second teaser in the video and only if it works by Day 6. Build it properly for the finals (Dec 16) using Rezolve live transcription over WebSocket. A live spoken Hinglish correction on stage is the moment that wins the room.
- **SKIP:** fine-tuning big models, multi-agent theatre, mobile app, ONDC integration code. Mention ONDC only as a scale path.

## 4. Three-minute video storyboard
1. **0:00–0:15 Hook.** Split screen. The baseline waits for the full sentence; Anumaan commits at word 6 of 9. Caption: "3 words sooner. 0 wrong."
2. **0:15–0:40 Problem and why it matters.** Voice-first India: elderly, low-literacy and visually impaired shoppers speak slowly and correct themselves. Every word of waiting costs latency and abandonment.
3. **0:40–1:30 Live run (belief bar).** Show three requests: (a) a clean early commit; (b) "black... no wait, white" with the rollback flash and re-search; (c) a late constraint, "under 1500", where the agent *holds* because the hazard is high and shows why.
4. **1:30–1:50 Hinglish run.** "Mujhe Nike ke joote chahiye, size 9, kaale nahi safed."
5. **1:50–2:20 Architecture in one diagram.** Parser/LLM → slot beliefs → speculative search (Rezolve semantic search) → exact catalogue scorer → commit policy → verify against the full request. Label the Rezolve capabilities explicitly.
6. **2:20–2:45 Numbers.** Benchmark table vs baseline (earliness, accuracy, wrong commits = 0, searches per request), the Pareto curve, and cost per 1,000 requests.
7. **2:45–3:00 Vision.** Same engine for kirana WhatsApp orders and ONDC voice storefronts. Close on the name.

## 5. Ten-minute finals pitch
1. (0:45) Story: Dadi orders chappals by voice and changes her mind mid-sentence.
2. (1:00) Problem framed as a decision under uncertainty: earliness vs wrong commits.
3. (1:30) Core idea: speculate, verify, commit. Analogy table, kept honest.
4. (2:30) **Live demo:** typed run, then a jury-supplied correction, then live voice Hinglish. Have a pre-recorded fallback ready.
5. (1:30) Results: benchmark, Pareto curve, ablations (no rollback / no hazard / uncalibrated τ). The ablations show depth.
6. (1:15) Feasibility: p50/p95 latency per word, credits per request, ₹ per 1,000 sessions, and how it scales to 1M SKUs (ANN shortlist, then the exact scorer on the top-k).
7. (0:45) Impact and roadmap: ONDC, merchants, accessibility.
8. (0:45) Ask and close.

## 6. Likely jury questions
- **"Why not just wait? Accuracy is the same."** Earliness is scored, and in voice it is real latency. We match baseline accuracy because every commit is *re-checked against the full request* before it is final.
- **"How do you guarantee zero wrong commits?"** We can't promise it on unseen data. τ is calibrated on held-out folds with a safety margin, and we report the dev-fold wrong-commit rate with its confidence interval. Commits also need a margin over the runner-up, not just top-1 confidence.
- **"Does this scale beyond 1,000 products?"** The exact posterior becomes ANN retrieval (Rezolve semantic search) plus exact rescoring of the top-k. Latency numbers are on slide 6.
- **"Is the LLM in the hot path per word?"** No. A deterministic parser and lexicon handle most words; the LLM is called only on ambiguity or a correction. That is our cost lever, and we can show the call-rate stats.
- **"Where exactly is Rezolve used, and what if it is down?"** Name the calls (semantic search for speculative pre-fetch; conversational finder at the commit-or-wait step). Fallback is local search.py. We degrade to the baseline; we never fail.
- **"Adversarial input: 'not red', 'anything but Nike'?"** Show negation handling live.

## 7. Abstract outline (≤500 words)
1. **Problem and impact (80):** voice-first, code-mixed commerce; the cost of waiting and of wrong orders.
2. **Approach (150):** slot beliefs → speculative search → rollback on correction → calibrated commit policy with a late-constraint hazard → final verification.
3. **Innovation (80):** speculative execution for commerce, a risk-calibrated stopping rule, a search-budget dial.
4. **Results (70):** dev metrics vs baseline. Wrong commits: 0. Earliness gain in words and %. Searches per request.
5. **Rezolve capabilities used (40):** semantic search plus the conversational finder; transcription for voice.
6. **Cost and scale (50):** credits per request, ₹ per 1,000 sessions, latency per word, path to 1M SKUs.
7. **Build summary (30):** stack, repo, reproducibility command.

**Bottom line:** win on *zero wrong commits plus a visible earliness gain*, tell the story with the belief bar and the rollback flash, and keep every analogy backed by code.
