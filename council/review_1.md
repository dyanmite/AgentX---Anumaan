# Review 1 (stage 2, anonymous peer review)

## Response 1 (LLMOps cascade)
- **Strongest idea:** It uses search-space collapse as the confidence signal, keeps the cascade cheap, caches by filter tuple, and records a trace per word for offline replay with a threshold slider. That replay is the right tool for tuning, and it makes a strong finals demo.
- **Biggest flaw:** There is an LLM on the hot path (L2 on about 8% of words) and a BERT tagger trained on about 300 requests. Both add nondeterminism and overfitting risk for little gain on a closed vocabulary of about 1,000 items. Two numbers contradict each other: L2 is listed at 300-800 ms and also given a hard 150 ms timeout.
- **Benchmark misreads:** "Speculative top-K searches in parallel" and Rezolve semantic search on every prefix will likely be counted as wasted searches by evaluate.py. It also claims "fallback = baseline guarantees accuracy >= baseline", which is false if commits are irrevocable, because an early wrong commit replaces a correct answer the baseline would have given at the end. Latency does not affect the Round 1 score.

## Response 2 (red team)
- **Strongest idea:** It gives ten hard "never commit when" gates (open number span, correction cue in the last 2 tokens, unresolved disjunction, tie margin) and a prefix-level robustness suite with an expected commit point for each case. That makes it the best guard for the wrong-commit metric and for live jury tests.
- **Biggest flaw:** It has no earliness model at all. Several gates are invented or too strict. Rules for gifts, UK/US size systems and "filter not in catalogue" probably do not apply, since targets are defined by 5 catalogue columns. A rule like "contains 'and'" would block many valid commits. 250 hand-written cases in 8 days is expensive.
- **Benchmark misreads:** "Ask" on a tie does not exist in a streaming benchmark. Zero wrong commits reached by never committing early scores no earliness.

## Response 3 (ML/algorithms)
- **Strongest idea:** It commits on hypothesis-robust uniqueness. Adding constraints can only shrink the set, so if every live parse leaves the same single product, that product is the target. It also stores number spans as interval sets, marks open tokens (a brand starting "Under", "rose" vs "rose gold"), and plans day-1 oracle analysis of t* (the first word where the gold filters already leave only the target) plus a tie-break audit. This is the most correct and most testable core.
- **Biggest flaw:** It claims "accuracy >= baseline guaranteed by construction", which has the same error as Response 1. It also assumes uniqueness comes early. If budget or size usually arrives last, t* may be close to the end and earliness gains small. The plan needs the oracle analysis to decide whether a prior-based commit is worth its risk. Learn-then-Test on 300 requests has little statistical power, and τ near 0 means (R) adds complexity for little effect.
- **Benchmark awareness:** It is the best of the four. It asks first whether local filtering counts as a search, whether commits can be revised, and what the tie-break rule is.

## Response 4 (narrative)
- **Strongest idea:** It frames the system as speculative execution with rollback, shows a belief bar and a shrinking candidate set, gives an honest table of how much hype each analogy carries, and makes a clear do/skip call on stretch goals (budget knob and Hinglish yes, voice in finals only). It is good material for presentation and innovation points.
- **Biggest flaw:** It is not a technical plan. The numbers in the storyboard ("word 6 of 9") are made up. The jury answer "we match baseline because every commit is re-checked against the full request" is either wrong (irrevocable commit) or makes earliness meaningless (revocable commit).
- **Benchmark misreads:** It puts an LLM fallback on corrections, which is nondeterministic.

## Conflicts
1. **LLM at runtime:** Responses 1 and 4 put one in the loop; Responses 2 and 3 keep it out. **Responses 2 and 3 are right for benchmark mode** (deterministic and reproducible). An LLM is acceptable only offline (growing the lexicon, generating stress data) and in a separate demo mode.
2. **Basis for commit:** Responses 1 and 4 use a probabilistic threshold; Response 3 uses logical uniqueness; Response 2 uses hard gates. **Use Response 3's (H) gate with Response 2's rules as additional gates.** Add a calibrated probabilistic layer only if the oracle t* shows that uniqueness alone leaves large earliness on the table.
3. **Rezolve at runtime:** Response 1 runs semantic search on every prefix. Response 3 uses Rezolve offline, for unknown tokens, and as a one-call finder veto at commit. **Response 3 is right for the metrics.** The finder veto at commit (both agree on it) keeps Rezolve load-bearing and visible to judges.
4. **Guarantee language:** Response 4's honesty ("cannot promise, report the confidence interval") beats the "guaranteed" claims in Responses 1 and 3.

## Missing from all four
- A **search-at-commit-only** policy. If local bitset filtering is not counted as a search, the minimum is 1 search per request. Every speculative call is pure cost against the wasted-search metric.
- **Per-position statistics from dev:** which slot tends to come last, and how likely trailing filler words are. This gives a free hazard prior and shows the realistic earliness ceiling.
- **Cross-slot inference from the joint catalogue distribution**, e.g. a brand that sells only one category. Uniqueness captures this implicitly; say so explicitly.
- **Reproducibility:** judges re-running the repo without Rezolve credits need cached or recorded Rezolve responses and a flag to run offline.
- An explicit **"no match / abstain" policy** for requests that yield an empty or infeasible set.

FINAL RANKING: Response 3 > Response 1 > Response 2 > Response 4
