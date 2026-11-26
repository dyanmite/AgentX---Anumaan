# Review 2

## Response 1 (LLMOps cascade)
- Strongest: cascade L0 rules / L1 small model / L2 LLM, with search-space collapse as the confidence signal, plus a trace and replay dashboard whose threshold slider replays on logged traces (earliness vs risk Pareto). It fits the "TrueFoundry-style" team and the Feasibility/Cost (15) and Technical-depth (20) criteria.
- Flaw: it trains a DistilBERT tagger on about 300 dev requests, which is overkill and under-calibrated. Isotonic or temperature calibration on 300 samples cannot support "zero wrong commits". Its commit rule is a probability threshold T plus a margin, which is weaker than a logical uniqueness proof. The cost table rests on an invented $0.002/search credit price. Heavy gateway and observability work may eat the 8 days.
- Benchmark misread: it assumes Rezolve semantic search is useful for early search. A closed-world 1,000-row catalogue filtered locally is exact and free, so the paid search adds noise and "wasted searches" if the evaluator counts it. It also assumes L2 LLM latency is tolerable, but the benchmark is likely offline and word-indexed, so latency does not affect earliness.

## Response 2 (red team)
- Strongest: the failure-mode table and the "never commit when" hard gates. Negation, open number spans ("under two" then "thousand"), "or" disjunction, fuzzy brand match, UK/US size, and gift phrasing are all realistic traps for the hidden set and the live jury. The 250-case test suite with a held-out split is directly actionable.
- Flaw: it is a list of gates only, with no architecture or earliness story. Several gates over-block: any "or", "and", or fuzzy match, bare size, and a trailing function word each cost earliness for little gain. They should be conditional on the hypothesis still changing the answer, which is what Response 3 does. Gift and STT handling is speculative and probably not in the data.
- Benchmark misread: it treats every rule as absolute and never mentions that the metric trades earliness against wrong commits. Blocking too hard drops earliness to baseline.

## Response 3 (ML / algorithms)
- Strongest: hypothesis-robust uniqueness. Extra constraints only narrow the set, so if all live parses (including open number spans) give the same single product, commit. It also adds an oracle analysis on dev (t*, the ceiling on earliness), Learn-then-Test and Clopper-Pearson bounds, deterministic runtime, and a day-1 plan that reads evaluate.py first. This is the most likely winner on the benchmark (25) and on innovation.
- Flaw: it ignores that the target may not be unique under the final filters (it half-acknowledges this). It also overlooks that the target may not be the unique match of the filters so far. "Commit when unique" is safe only if no future word can be a correction, and its stability gate (S) handles only part of that. Non-monotone edits such as "black, no wait, white" can still turn a unique-so-far product into a wrong one, and the hazard model must be learned from only a few dev examples. A beam of 32 hypotheses is likely more than needed. Rezolve use is thin, offline and veto-only, which risks the "must use Rezolve" requirement looking decorative.
- Benchmark behaviour: it correctly says to confirm whether local filtering counts as a "search". Whether an evaluator penalises searches only when they are not used is the key unknown.

## Response 4 (strategy / narrative)
- Strongest: the video storyboard, 10-minute pitch, likely jury Q&A, and the honest-analogy table (speculative execution and rollback, risk-controlled thresholds). The Hinglish "do / skip" call and the abstract outline map straight onto the Round 1 deliverables. The "belief bar" demo is memorable.
- Flaw: no algorithmic substance beyond naming Learn-then-Test and a hazard term. "Speculation with rollback" is partly a misframe: commits are final, so rollback only applies to searches. Presentation is 10 points, so most of its value is capped.
- Benchmark misread: it says "commits at word 6 of 9" and similar numbers before seeing data.

## Conflicts
1. Probability threshold vs logical uniqueness: Response 3 is right. On a closed catalogue, uniqueness plus hard gates beats a calibrated classifier, with the classifier only as a residual risk gate. Response 1's "calibrated T" is the fallback for non-unique cases.
2. LLM in the loop: Response 3 (none on the critical path) beats Response 1 for the benchmark. Response 1's cascade is right for the finals story (unknown phrasing, Hinglish). Use an LLM-free path with an L2 fallback only for out-of-vocabulary tokens.
3. Blanket gates (Response 2) vs conditional gates (Response 3): conditional is right, because a gate matters only if resolving it could change the product.
4. Rezolve: Response 1 and 4 make it a load-bearing early search; Response 3 makes it an offline and veto role. Safer middle: use semantic search for out-of-vocabulary tokens and for the architecture note, and measure credits and wasted searches.

## Missing from all four
- Learning the tie-break rule and the target definition from dev (Response 3 touches it; the others ignore it).
- Measuring the dev oracle ceiling before tuning; only Response 3 does.
- Submission logistics: a single reproducible `run.sh` that emits outputs on dev, a fixed random seed, and a repo ready by day 6.
- Distribution shift: the hidden set may use paraphrases and different corrections than dev, so build a stress set from catalogue rows and hold out templates.
- A first-class story for "wrong commits heavily penalised": abstaining is always safe (fallback to baseline), so report the full Pareto and pick the conservative end.
- Parsing risk with a dataset-specific vocabulary (brand tokens that collide with words) tested automatically from the catalogue.

FINAL RANKING: Response 3 > Response 1 > Response 2 > Response 4
