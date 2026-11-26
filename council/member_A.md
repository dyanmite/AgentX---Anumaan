# Council Member A: ML / Algorithms lead proposal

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
