# Council Member C — Strategy & Narrative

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
