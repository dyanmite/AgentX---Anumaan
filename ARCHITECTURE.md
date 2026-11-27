# Anumaan: architecture note

```
word ──► [1] Parser (nlu.py) ────────► reading: 5 slots · exclusions · open? · tail?
            re-reads the whole prefix each word; last positive mention wins
                     │
                     ▼
         [2] Candidate planner (agent.py)
            complete cached result list covers the reading? → narrow it locally (0 searches)
            else, once confidence could clear the bar      → ONE counted tools.search(filters, k=10)
                     │
                     ▼
         [3] Confidence = P(only fit) × P(no correction still coming)
            commit when confidence ≥ 0.975                         → {"commit": id, "confidence": c}
                     │
                     ▼
         finish(): re-check against the full request → final answer (never trusts the early commit)
```

**1. Parser.** Every word re-parses the full prefix (well under 1 ms), so corrections never leave stale state. It handles:
- **Values:** longest-match phrases from a catalogue-derived vocabulary plus synonyms ("floaters" → sandals, "navy blue" → navy, "bhura" → brown). Ambiguous words like "shoes" become a *set* of categories, never a guess.
- **Numbers:** spoken spans ("one thousand five hundred", "saadhe teen hazaar", "0.8k", "₹1,500"). They are split correctly when adjacent ("6,000 7 UK" is a price and a size) and labelled as price or size from cues ("under", "se kam", "UK", "waist", "number").
- **Corrections:** "make that", "I mean", "nahi", "matlab", "or rather" and others. The last positive mention wins and the replaced value is shown struck through.
- **Negations:** "not black" and "kaala nahi" become exclusion filters.
- **Open:** an unfinished number, a dangling cue ("under", "in", "I…") or a phrase that could still grow marks the reading as still in progress.
- **Tail:** closing words ("for my dad", "please", "chahiye", "milega?").

**2. Searches.** The rules require every product lookup to be a counted search, and wasted searches cost 0.02 each. A search that returns fewer than *k* results is *complete*, so any later reading that only narrows it is resolved locally. Result: **1.00 searches per request on dev, 0 wasted**.

**3. Confidence decides commit or wait.** Every word returns a confidence, and the agent commits when it reaches the threshold (0.975 by default):

> confidence = P(the top candidate is the only fit) × P(no correction is still coming)

- **P(only fit)** is exact once a complete search has run: 1 / number of products that fit. Before that it is estimated from the catalogue's facet statistics.
- **P(no correction is still coming)** is measured on dev by where the last word sits. Extra words can only shrink a unique set, so only a correction can overturn it, and corrections attach to values (`analysis/risk_sim.py`, `analysis/cue_risk.py`):

| Last word | Commit wrong (dev) | Stability used |
|---|---|---|
| a value ("…size nine") | **9.4%** | 0.906 |
| opens a new phrase ("…small, below") | **~5%** | 0.95 |
| neutral word (no filter, opens nothing) | 0 | 0.98 |
| closing word ("for my dad", "please", "chahiye") | **0 of 182** | 0.99 |
| still speaking (unfinished number, dangling cue) | – | 0.5 |

The policies are thresholds on this one scale: `tail` 0.985, `eager` 0.975 (default), `bold` 0.94. The ledger's "risk dial" shows the trade-off: bold scores +0.5 but makes 3 wrong commits; the default makes 0. With 0 wrong in 182 commits, the true wrong-commit rate is below 1.65% at 95% confidence (rule of three).

**Challenge requirements → where they are met**

| Requirement | Where |
|---|---|
| Filter prediction from a partial request, with a confidence that decides commit or wait | `nlu.parse` (filters every word), `Agent._confidence`, threshold in `Agent.observe` |
| Early searches, checked against the full request before the answer is final | `Agent._search` / `_candidates`; `Agent.finish` re-checks |
| Mid-request corrections and late constraints | last positive mention wins; negations become exclusions; 100% accuracy on both dev tags |
| Stretch: Hindi–English code-mixed | Hindi numerals, "nahi"/"matlab" corrections, Hinglish colours and tails; 100% on the code_mixed tag |
| Stretch: tunable limit on wasted searches | `Agent(max_wasted_searches=n)`; holds on every request (`tests/test_agent.py`). Adjustable live in the console (**Extra searches** on Listen), and the Ledger's **Search limit** table scores each cap with `evaluate.py` |
| Stretch: voice demo | the console's **Speak** button streams browser speech-to-text into the same per-word loop (`initVoice` in `console/static/app.js`). Input is append-only: a word the agent heard is never taken back, even when the recogniser later rewrites it |

**Results** (official `evaluate.py`):

| Set | Score | Accuracy | Wrong commits | Searches/request |
|---|---|---|---|---|
| dev | **43.9** (baseline 20.0) | 100% | 0 | 1.00 |
| Unseen wording I (600 requests) | 43.2 | 95.3% | 0 | 1.02 |
| Unseen wording II (600 requests) | 43.6 | 96.3% | 0 | 1.01 |

All misses on the unseen-wording sets are words deliberately left outside the lexicon (the out_of_vocab tag). They never cause a wrong commit: an unknown word leaves several products standing, so the agent waits.

**Cost and scale.**
- No LLM sits on the scored path. Latency is under 1 ms per word on one CPU core (0.5 to 0.8 ms mean across runs, p95 about 1.4 ms; the Ledger measures it live, so the exact figure varies by machine).
- The parser cost depends on sentence length, not catalogue size.
- At millions of SKUs:
  - vocabularies are built per tenant from facet values;
  - the "complete list" trick still holds because filters are applied server-side;
  - a semantic (embedding) search can replace the keyword search behind the same counted interface.
