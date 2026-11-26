# ANUMAAN — Certified Anticipatory Commerce
### AgentX Challenge 1 · Techfest IIT Bombay 2026-27 · Solution Blueprint (LLM Council synthesis)

> **"Speculate early. Commit only when it's provable."**
> A shopping agent that predicts filters word by word, keeps a set of possible readings of the half-finished sentence, and commits the moment *every possible ending of the sentence leads to the same product*, with a measured bound on how often it can be wrong.

Deadline: **30 Nov 2026, 23:59 IST** (8 days from 22 Nov). Finals 16–18 Dec.
Council inputs: `council/member_A..D.md` (proposals), `council/review_1..3.md` (anonymous peer reviews).
Council verdict: **Algorithms proposal (A) ranked #1 by all 3 reviewers.** Systems proposal (B) and red-team proposal (D) split second place. Strategy proposal (C) came last on substance, but its pitch and video material are adopted.

---

## 0. VERIFIED from the starter kit (22 Nov). This section overrides anything below it.
Kit: `starter_kit/ps1-anticipatory-commerce/`: `evaluate.py`, `search.py`, `catalogue.csv` (1,074 rows), `dev.jsonl` (300 requests), `README.md`. Python standard library only.

**Agent interface:** a class `Agent(tools)` with these methods:
- `start(id)`
- `observe(word)`, which returns `None`, `{"commit": pid}` and/or `{"filters": {...}, "confidence": x}`
- `finish()`, which returns the final pid

**Exact scoring per request (×100, averaged):**
```
(0.4 + 0.6 × earliness  if final answer right, else 0)  − 1.0 × wrong_commits  − 0.02 × min(searches−1, 10)
earliness = (n − word index of first commit of target) / n ; 0 if ANY wrong commit or wrong final
```

**What this means for the design:**

| Fact | Consequence |
|---|---|
| Baseline = **20.0** (accuracy 0.527, 1.53 searches/request). It doesn't parse number words, synonyms, "medium", or Hindi | **Accuracy is the big lever.** At 100% accuracy with 1 search per request, the score is **40** even with zero earliness |
| Oracle earliness = **16.3%** of words. In **102 of 300** requests no earliness is possible at all | Earliness can add **at most ~9.8 points** (max total ≈ 49.8). Most of it comes from cutting off filler tails ("for my dad", "need it this week", "chahiye please") |
| Commits **can be revised**, but **each wrong commit costs −1.0** and zeroes earliness | One wrong commit wipes out the earliness gain of ~10 requests. Wait unless P(wrong) is < ~5% |
| Every search, local or external, costs 0.02 (after the first, capped at 10) | 5 extra searches per request = **−10 points = the entire earliness upside**. Searching is a budgeted decision |
| README: *"Treat the catalogue as a remote store: read catalogue.csv as much as you like to build vocabularies or train models, but at run time look products up through searches you count. The jury reads the code."* | **No in-memory product index at runtime.** Product IDs must come from counted searches. Vocabularies and models trained on the catalogue are allowed |
| `tools.record_search(n)` must be called for every external (e.g. Rezolve) search | A Rezolve search should **replace** a local search, not be added on top. Rezolve's best zero-cost role is **offline vocabulary/synonym building** (explicitly allowed) |
| Tags: correction 55 (18%), late_constraint 50 (17%), code_mixed 25, plain 177 | 13 of the 55 corrections come **after the request sounded finished** ("…below 800. no, change that to large"). That is the main trap for early commits |
| Generator pattern: `[content] [correction?] [late constraint?] [filler tail?]`. Late constraints use cues like "oh and", "one more thing", "and make sure it's", "aur haan". Corrections use "make that", "oops", "sorry", "I mean", "wait, I meant", "actually, make it", "no no", "no, change that to", "or rather", "nahi", "matlab" | **Commit signal = candidate set unique AND the filler tail has started** (or a stability window has passed). Filler vocabulary can be learned from dev |

**Vocabulary the parser must cover (seen in dev):**
- **Category synonyms:**
  - floaters / slides → sandals
  - hooded sweatshirt → hoodies
  - joggers / trackpants → track pants
  - jogging shoes / running sneakers → running shoes
  - bag pack / rucksack → backpacks
  - headset → headphones
  - denims / pair of jeans → jeans
  - tee / tshirt / t shirt → t-shirts
  - wrist watch → watches
- **Colours:**
  - navy blue → navy
  - gray → grey
  - olive green → olive
  - golden → gold
  - laal → red
  - bhura → brown
  - "navy like" → navy
- **Sizes:**
  - small / large / extra large / extra small → S / L / XL / XS
  - double XL / 2XL → XXL
  - UK 9 and "9 UK" → 9
  - 32 waist → 32
  - das number → 10
- **Prices:**
  - "forty five hundred", "one thousand five hundred", "0.8k", "1.5k", "1,500", "₹1,500", "rs 7500", "Rs. 4000" (not 4000.0)
  - Hindi: "pandrah sau", "satrah sau", "saadhe teen hazaar", "paanch hazaar"
  - price cue words: "under / below / within / up to / max / budget / not more than / less than", and Hindi "se kam", "tak", "ke andar"

**Questions to post in the Techfest portal (Doubt section):** (a) Is a large `k` acceptable, i.e. pulling a candidate list once and narrowing it locally? (b) Is a model that encodes catalogue facet counts acceptable as a "trained model"? (c) How will the Rezolve requirement be checked against the `record_search` accounting?

## 1. The core insight (what wins the benchmark)

The catalogue is a **closed world of ~1,000 products**. The target satisfies the final filters.
If the constraints parsed so far are *true* constraints, and exactly **one** product satisfies them, that product **must** be the target. More words can only add constraints, and added constraints only shrink the set.

So once the set is unique, only **three** things can make a commit wrong:

| # | Failure source | Example | Our defence |
|---|---|---|---|
| 1 | **Parse error** | "Under" parsed as a price word but it is the brand *Under Armour*; "rose" read as a colour but it becomes "rose gold" | Catalogue-derived trie with **open-token marking** and a hypothesis beam |
| 2 | **Unfinished value** | "under two…" → 2 / 200 / 2,000 / 2,500 | Numbers stored as **interval sets** until a closing token arrives |
| 3 | **Non-monotone edit** | "black — no wait, white", "not Nike" | Correction/negation layer + **stability window** + hazard model |

**The commit rule is logical, not a vibe score.** We don't ask "is the model 90% sure?". We ask: *across every live reading of the words so far, including every way an unfinished number or phrase could complete, is the product the same single item?* If ambiguity can't change the answer, we don't wait for it to resolve.

Example: after "under two", if 2,000, 2,500 and 200 all leave the same single product, commit now.

## 2. Architecture (per incoming word, deterministic, no LLM on the scored path)

```
word ─► [1] Incremental lexicon/trie parser (catalogue vocab + synonyms + Hinglish)
          │  marks OPEN tokens; number spans → interval sets; operators either side (Hindi "2000 se kam")
          ▼
        [2] Hypothesis beam (≤ ~8–16 parse states)  ◄── [3] Correction / negation layer
          │                                              ("no", "wait", "actually", "I mean",
          │                                               "make it", "nahi", "matlab", "not", "bina")
          │                                              same-slot override; old value → exclusion
          ▼
        [4] Candidate engine: COUNTED search when the parse predicts the set is (near-)unique;
            later narrowing filters the already-retrieved list locally (no new search);
            a correction that widens the set triggers one re-search  (see §0: no runtime catalogue index)
          ▼
        [5] Commit gate = (H) ∧ (S) ∧ (G) ∧ (R)  ──► COMMIT / WAIT
          ▼
        [6] Search scheduler (budget B) ─► Rezolve semantic search / product finder (verifier)
          ▼
        [7] Trace emitter → replay dashboard (every word: beliefs, set size, gate states, cost)
```

### Commit gate (precise)
- **(H) Hypothesis-robust uniqueness:** every live hypothesis h gives candidate set C(h) = {p}, the same p for all.
  - If dev shows the full filters often match several products, learn the **tie-break rule** (cheapest? search.py rank? lowest id?). (H) then becomes "the same top-ranked p under all hypotheses".
- **(S) Stability:** at least w words since the last correction cue, and since the slot that made the set unique was filled. w is learned from dev statistics on where corrections land.
- **(G) Hard gates, conditional:** red-team rules apply *only when the ambiguity could change the answer*:
  - an open number span;
  - an unresolved "or"/"ya";
  - a dangling operator ("under", "size", "from");
  - a negated or just-corrected value;
  - a fuzzy-only match (no exact or curated synonym);
  - an unknown word sitting in a slot.

  (All reviewers flagged that blanket gates would kill earliness.)
- **(R) Residual risk:** a small monotone gradient-boosted model gives P(wrong | features) ≤ τ. τ is chosen by **Learn-then-Test** (Clopper–Pearson upper bound, cross-validated on dev). Honest claim: "wrong-commit bound holds on held-out dev folds." It is **not** a guarantee on the hidden set. (300 requests with 0 errors still means a true rate of ≤ ~1% at 95% confidence: the rule of three.)
- **Decision-theoretic link:** commit iff P(wrong) × penalty < expected earliness gained. Once evaluate.py's penalty is known, τ follows from it.

> ⚠️ Council correction: "accuracy ≥ baseline **by construction**" is **false** if commits are irrevocable. An early wrong commit loses a request the baseline would have got. Accuracy ≥ baseline holds only because wrong commits ≈ 0. With no commit, we fall back to exactly the baseline's full-request answer.

### Corrections & late constraints (a must-have and 15 robustness points)
- **Same-slot replacement:** the new value overrides and the old value becomes an exclusion ("white, not black").
- **Late new slot:** narrows the set, so it is safe by monotonicity if the earlier set was truly unique.
- **Hazard prior from dev:** which slot tends to come last, and how far after a value corrections land.
- **If evaluate.py lets a provisional answer be revised:** keep a provisional pick, re-check it every word, finalise at the first point where all gates pass, and re-validate at the end ("early search checked against full request").

## 3. Search budgeting (wasted searches are scored)
- VERIFIED: every product lookup must be a counted search (§0). The *parser's* belief state needs no search. Only product retrieval does.
- Default policy is **search-at-commit**: about 1 counted search per request. Search once the parse predicts a (near-)unique set, use `k` large enough that a result count below `k` proves the set is complete, then narrow later locally on that list. Extra searches only when the canonical constraint tuple changes *and* the result could change the decision (value of information).
- Results cached by constraint tuple. No speculative top-K fan-out unless it is measured to pay off.
- **Tunable budget B** (stretch goal) → report the **earliness vs searches Pareto curve** with our operating point marked.

## 4. Rezolve Labs capabilities (load-bearing, each shown in an ablation)
| Capability | Role | Why it isn't decorative |
|---|---|---|
| **Managed Knowledge Retrieval** | Holds the catalogue knowledge base that the search capabilities query | Required by the product search capabilities |
| **Semantic Product Search** | (a) Offline: grow the synonym and Hinglish lexicon by mapping vocabulary through semantic search (cached). (b) Runtime: ground **unknown tokens** to slot values ("sneakers" → running shoes, "joote" → shoes). (c) The counted search at commit time | Removes most out-of-vocabulary failures on the hidden set |
| **Conversational Product Finder** | **Independent commit verifier:** one call when (H) first fires. If it disagrees, the commit is vetoed, and its answer is also a feature for (R) | A second opinion that lowers wrong commits. Ablation: with vs without the veto |
| **Live Transcription** (finals) | WebSocket transcript → same per-word loop; partial-transcript revisions map onto correction handling | The voice + Hinglish live demo |

**Reproducibility:** record and replay Rezolve responses (`--offline` flag) so judges can re-run the repo without credits. **Fallback:** if Rezolve is down, the agent only gets more conservative (vetoes never fire) and never fails.

## 5. Where the team's LLMOps strengths win points (Technical depth 20 + Feasibility 15)
- **Model gateway for *demo/live mode only*:** an LLM (small, cached, 150 ms timeout) repairs genuinely ambiguous Hinglish or free-form input. It may *propose* slot values but is **never the commit basis**. Benchmark mode stays deterministic.
- **Trace + replay dashboard:** scrub any request word by word, with belief bars, the candidate-set curve (1000 → 37 → 4 → 1), gate lights and commit flash. A **threshold slider re-plays all 300 dev traces live** to show the earliness / wrong-commit / searches trade-off.
- **Measured** p50/p95 latency per word and credits per request, plus ₹ per 1,000 sessions (measure on day 1–2; don't invent prices).
- **Scale story (1M+ SKUs):**
  - facet dictionaries auto-built per tenant;
  - bitmap facet indexes for set counts;
  - Rezolve semantic ANN shortlist followed by exact rescoring;
  - cost depends on how ambiguous the sentence is, not on catalogue size;
  - traces become the training flywheel.

## 6. Day-1 analysis (do before writing the policy)
1. Read **evaluate.py**. Pin down:
   - the earliness formula;
   - the wrong-commit penalty;
   - whether commits can be revised;
   - what counts as a search and as a *wasted* one;
   - how accuracy is defined;
   - the agent interface.
2. **Oracle ceiling t\*:** feed the *gold* filters revealed so far into the catalogue and find the first word where the set equals {target}. This is the best earliness possible.
   - If t\* is near the end for most requests (for example because the budget always comes last), earliness must come from the catalogue's joint distribution or a target prior. Decide that policy *with numbers*.
3. **Catalogue audit:**
   - multi-word values and prefix collisions (Under / Under Armour, rose / rose gold, extra / extra large);
   - words shared across slots;
   - duplicate filter tuples;
   - the tie-break rule.
4. **Dev statistics:**
   - order in which slots appear;
   - correction frequency and position;
   - Hinglish share;
   - number formats.

## 7. Robustness test suite (~150 cases built quickly, from catalogue rows + templates)
Corrections early and late (30) · negation (15) · number spans in words, digits, k, hazaar, lakh, under/between (25) · colour/brand synonyms and misspellings (20) · Hinglish (25) · disjunction and multi-value (10) · ties, empty set, garbage (10) · adversarial phrasings written by a teammate who hasn't seen dev (15).
Each case has the expected slot state per word and the expected earliest safe commit. Hold out templates and run this in CI.

## 8. 8-day plan (4 people) — submit on Day 7, Day 8 is buffer
| Day | P1 Algorithms / policy | P2 Parser / robustness | P3 Rezolve / infra | P4 Dashboard / story |
|---|---|---|---|---|
| 1 (23 Nov) | evaluate.py deep read, oracle t\*, dev stats | catalogue audit, trie + lexicon v0 | Rezolve account + coupon, knowledge base loaded, measure latency and credits per call | trace schema, repo skeleton, `run.sh` |
| 2 | candidate engine + (H) gate; **end-to-end evaluate.py run** | number intervals, operators, Hindi numerals | semantic search client + record/replay cache | dashboard v0 (word scrubber) |
| 3 | stability gate (S), hazard prior | correction / negation layer | product finder verifier + ablation hook | belief bars, candidate curve |
| 4 | residual model (R) + Learn-then-Test calibration | Hinglish lexicon (semantic search assisted) | search scheduler + budget B | threshold slider / Pareto replay |
| 5 | Pareto sweeps, choose operating point | stress suite of ~150 cases, fix failures | out-of-vocabulary grounding via semantic search; `--offline` mode | architecture note draft |
| 6 | **feature freeze**; ablations table | adversarial pass by an outsider | latency/cost numbers; voice prototype (optional) | abstract (≤ 500 words) |
| 7 (29 Nov) | final dev outputs | regression run | repo cleanup | **3-min video**, Drive folder, **SUBMIT** |
| 8 (30 Nov) | buffer | buffer | buffer | buffer |

Finals prep (1–15 Dec): Rezolve live transcription voice demo, live Hinglish corrections, a pre-recorded fallback, and Q&A drills.

## 9. Pitch & impact (from Strategy member C, cleaned of over-claims)
- **Why it matters:** India's next several hundred million shoppers are voice-first and code-mixed, and they correct themselves mid-sentence ("kaale nahi, safed"). Elderly, low-literacy and visually impaired users gain the most when an agent is fast *and* never wrong. The same engine powers ONDC / WhatsApp storefronts for small merchants.
- **Innovation hook:** *Certified anticipatory commit*: speculative execution for commerce, plus a stopping rule with a measured wrong-commit bound, plus a credit-budget dial.
- **Honest analogy table:**
  - speculative execution / rollback = speculative search + slot invalidation;
  - branch-predictor confidence = per-slot stability counter;
  - optimal stopping = a threshold policy tuned like a sequential test (not "we solved optimal stopping").
- **Video (3 min):**
  1. Split screen: baseline vs Anumaan, "N words sooner, 0 wrong" (real numbers only).
  2. Why it matters.
  3. Belief-bar runs: a clean early commit, then "black — no wait, white", then a late budget.
  4. A Hinglish run.
  5. One architecture diagram with Rezolve labelled.
  6. Benchmark table + Pareto curve + cost.
  7. Vision.
- **Jury Q&A ready:**
  - "Why not just wait?"
  - "How do you get zero wrong commits?" → measured bound + vetoes, not a promise.
  - "Scale to 1M SKUs?"
  - "Is the LLM in the hot path?" → no.
  - "What if Rezolve is down?"
  - "Not red / anything but Nike?" → demo it live.

## 10. Abstract skeleton (≤ 500 words)
Problem and impact (80) → Approach (150) → Innovation (80) → Results on dev vs baseline (70) → Rezolve capabilities (40) → Cost, latency and scale (50) → Build summary + reproduce command (30).

---
### Open questions: ANSWERED by the starter kit (see §0)
1. Commits can be revised, but every wrong commit costs −1.0 and zeroes earliness.
2. Every search counts (local `tools.search`, or external via `record_search`). Wasted = searches − 1, at 0.02 each, capped at 10.
3. The full filters always identify exactly one target ("the one product that fits them").
4. Score = (0.4 + 0.6·earliness if correct) − 1.0·wrong − 0.02·wasted. Break-even for an early commit: P(wrong) must stay below about 5–8%.

## 11. Dashboard & video: the "Anumaan Console" (one build, three uses)
A small web app (FastAPI backend wrapping the same `Agent` class + a single-page frontend; Streamlit is acceptable if time is short):
1. **Live mode:** type (or later speak) a request. Words stream in, and the screen shows:
   - per-slot belief chips with confidence;
   - correction cues flash red and the overridden value is struck out;
   - the candidate list from the last counted search, shrinking as filters narrow;
   - a search counter;
   - the commit gate lights (unique ✓, tail started ✓, stable ✓, risk ✓);
   - a big "COMMITTED at word 7 of 11" banner.
2. **Replay mode:** pick any dev request and scrub it word by word from the agent's trace log (`--log` + our own per-word trace).
3. **Benchmark panel:**
   - our score vs the baseline;
   - a by-tag table;
   - an earliness-vs-wrong-commits curve with a threshold slider that re-scores the logged traces;
   - searches per request.

**The 3-minute video** is a screen recording of the console with voice-over, following the storyboard in §9. Record it from replay mode so every number on screen is real. **Finals:** the same console, live, with jury-typed requests, plus Rezolve live transcription for voice.
