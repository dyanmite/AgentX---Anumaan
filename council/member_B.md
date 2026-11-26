# Member B proposal: "Gateway-Routed Anticipation" (LLMOps lens)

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
