# Review 3 (LLM council, stage 2)

## Per response

**Response 1 (gateway cascade, LLMOps lens)**
- Strongest idea: search-space collapse (candidate-set size after applied filters) as the confidence signal, plus caching searches keyed on the normalised filter tuple. This attacks the wasted-search metric directly.
- Biggest flaw: speculative top-K (K<=2) parallel searches add searches the scorer probably counts as waste. The L2 LLM sits on the critical path, which conflicts with the zero-wrong-commit priority. The cost table rests on invented LLM prices and an unverified credit price. The "commit-time verifier" re-runs the same filter check, so it adds nothing.
- Benchmark: an L1 tagger trained on about 300 dev requests, plus threshold calibration to zero wrong commits, is underpowered. The response does not say how the scorer defines a search.

**Response 2 (red-team, failure-mode lens)**
- Strongest idea: the failure taxonomy and the "never commit when" gate list. Negation, open numbers, dangling "or", and gift phrasing are exactly where wrong commits come from.
- Biggest flaw: several gates cost earliness and nothing estimates that cost (bare size always waits, fuzzy brand blocks commit, gifts lower the bar). The 250-case suite is not buildable in 8 days. "Ask or wait" on ties is not an option in an automated benchmark.
- Benchmark: it never checks which gates fire on dev. Without that, earliness drops silently.

**Response 3 (ML/algorithms lead)**
- Strongest idea: commit when every live parse hypothesis yields the same single product. Extra conjunctive constraints only shrink the set, so uniqueness is stable. Learn-then-Test risk control is principled. Its statement that zero wrong commits on 300 dev requests only bounds the true rate near 1% is correct (rule of three).
- Biggest flaw: monotonicity fails for negation and corrections, which it covers only with gates. Uniqueness over about 1,000 items with 4-5 attributes may rarely hold, so the learned tie-break does most of the work. The response admits this but does not size it.
- Benchmark: the most benchmark-aware plan. Day 1 is reading evaluate.py and computing the oracle earliness ceiling t*.

**Response 4 (strategy and narrative)**
- Strongest idea: the honest analogy table and the earliness-vs-searches Pareto dial. It is a good measurable story.
- Biggest flaw: "rollback" is meaningless if commits are final, and the response never says whether commits are revocable. The hazard features are unspecified. The storyboard asserts "commits at word 6 of 9, 0 wrong" before any measurement, which a judge can check and which will look like an overclaim. The Hinglish LLM fallback contradicts its own answer that the LLM is not in the hot path.
- Benchmark: it has no mechanism that maps to the scorer's definitions.

## Conflicts
1. **LLM in the hot path.** R1 uses it on about 8% of words, R4 on ambiguity, R3 never at runtime. R3 is right for benchmark mode. The LLM may propose slot values but should not be the commit basis, which matches R2.
2. **Calibrated score vs hard gates.** R1 and R4 rely on a threshold; R2 and R3 rely on gates or uniqueness. A conjunction is right. A score alone cannot be trusted with 300 dev examples, and gates cover the known dangerous cases.
3. **Speculative parallel search (R1, R4) vs search budget (R3).** R3 is right: dedup, count only useful searches, and cap fan-out at one unless measured.
4. **Conversational finder placement.** R1 uses it as a borderline oracle, R3 as a single veto at the moment of commit, R4 at the commit step. R3 is cleanest for credits and latency.
5. **Revocability.** R3 handles both cases; R4 assumes rollback. This is settled by reading evaluate.py.

## Ideas missing from all four
- A target prior: dev target frequencies can rank candidates and break ties better than search.py ordering.
- A replay harness that simulates live typing with injected corrections on dev, to measure wrong commits directly.
- Measuring Rezolve credit cost per call and the scorer's definition of a "search" before the design is frozen.
- Checking whether semantic search's top-1 is already correct on prefixes, and using that as a gating feature.
- An explicit guarantee that a request with no commit falls back to the baseline final answer.

FINAL RANKING: Response 3 > Response 2 > Response 1 > Response 4
