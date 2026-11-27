# Anumaan: certified anticipatory commerce

*Anumaan* (अनुमान, "informed guess") is a shopping agent for **Techfest IIT Bombay AgentX, Challenge 1**. It hears a request one word at a time, predicts the filters, and shows the product **before the shopper finishes**. It commits only once nothing left unsaid can change the answer.

| dev.jsonl (official scorer) | Anumaan | Baseline |
|---|---|---|
| **Score** | **43.9** | 20.0 |
| Accuracy | **100.0%** | 52.7% |
| Wrong commits | **0** | 0 |
| Earliness | 6.5% of words (best possible 16.3%) | 0% |
| Searches / request | **1.00** | 1.53 |
| Latency | under 1 ms / word, no model calls | n/a |

Results on wording the agent has never seen, from 1,200 generated requests using new synonyms, cues, fillers and number formats:

| Set | Score | Wrong commits |
|---|---|---|
| Unseen wording I | 43.2 | **0** |
| Unseen wording II | 43.6 | **0** |

New to the project? Start with **[DEMO_GUIDE.md](DEMO_GUIDE.md)**: what it does in plain English, and how to demo it.

## Run it

Python 3.9+, standard library only. Nothing to install.

```bash
python run_all.py                      # all tests + official evaluate.py on dev and both stress sets -> outputs/
python console/server.py               # the Anumaan Console -> http://127.0.0.1:8765
```

**Voice:** open the console in Chrome or Edge and press **Speak**. The browser's speech-to-text streams words into the agent as you talk. The last word is held back until the recogniser settles it, and the final answer is checked once you stop. It needs microphone permission and an internet connection, because the browser sends the audio to its own speech service.

To score with the official script directly:

```bash
cd starter_kit/ps1-anticipatory-commerce
python evaluate.py --agent ../../anumaan/agent.py --log ../../outputs/dev_results.jsonl
```

- Pass `--agent` as a **relative** path. `evaluate.py` splits the argument on `:` (`path:ClassName`), so absolute Windows paths like `C:\…` break.
- Keep the `anumaan/` folder together. `agent.py` imports `nlu.py` and `lexicon.py` from beside it.

## How it works (one paragraph)

On every word, `nlu.parse` re-reads the whole prefix into five filter slots. The last positive mention wins, so "black, no wait, white" ends as white. Negations become exclusions. Unfinished numbers ("under two…") and cue words ("I…", "up…") keep the request *open*.

Every word also returns a **confidence**, and the agent commits when it reaches **0.975**:

> confidence = P(the top candidate is the only fit) × P(no correction is still coming)

Extra words can only add constraints, so a unique match can't be overturned by them. Only a correction can, and corrections arrive right after a value (wrong 9.4% of the time if you commit there), never after a closing word ("for my dad", "please", "chahiye": 0 of 182). So confidence reaches the bar only when exactly one product fits **and** the shopper has moved on.

Options: `Agent(tools, trigger="tail" | "eager" | "bold")` picks the threshold (0.985 / 0.975 / 0.94), or set `commit_threshold=` directly. `max_wasted_searches=n` caps searches beyond the first.

Every product lookup is a counted `tools.search`. A search returning fewer than *k* products is a complete list, so later narrowing happens on that list without new searches. The result is one search per request. See [ARCHITECTURE.md](ARCHITECTURE.md).

## Repository

| Path | What |
|---|---|
| `anumaan/agent.py` | The `Agent` class `evaluate.py` loads: search planner, commit gate, trace |
| `anumaan/nlu.py` | Incremental parser: corrections, negation, number spans, Hindi numerals, open/tail state |
| `anumaan/lexicon.py` | Synonyms, Hinglish words, cue phrases (vocabulary only, no product ids) |
| `console/` | Anumaan Console (Listen / Replay / Ledger), standard-library server and vanilla JS |
| `tests/test_nlu.py` | 87 jury-style parser checks |
| `tests/test_agent.py` | Agent checks: every commit clears the threshold, the search cap holds, 0 wrong commits |
| `analysis/` | Risk measurements (`risk_sim.py`, `cue_risk.py`) and the unseen-wording generator |
| `outputs/` | `evaluate.py` logs and reports on dev and both stress sets |

## Rules we hold ourselves to

- The agent never reads `dev.jsonl` or any test data at run time.
- It reads `catalogue.csv` only to build vocabularies and facet statistics, never to look up products.
- Every lookup is a counted search, and external searches call `tools.record_search`.
- No LLM is on the scored path, so results are deterministic and reproducible.
