# Anumaan: progress handoff (updated 23 Nov 2026)

## Done
- Agent: `anumaan/`.
- Console: `python console/server.py`, then open http://127.0.0.1:8765.
- Tests: 87/87 parser checks and the agent checks pass.
- `python run_all.py` reproduces every number into `outputs/`:

  | Set | Score | Wrong commits | Searches/request |
  |---|---|---|---|
  | dev | **43.9** (baseline 20.0) | 0 | 1.00 |
  | stress | 43.2 | 0 | 1.02 |
  | stress2 | 43.6 | 0 | 1.01 |

- Docs:
  - `README.md`
  - `ARCHITECTURE.md` (1-page note)
  - `ABSTRACT.md` (489 words)
  - `VIDEO_SCRIPT.md` (3-minute shot list)
  - `SOLUT## Rule change (23 Nov)
The organisers removed every Rezolve Labs requirement (new PDF `new guidilines.pdf`; the starter kit link is unchanged, byte-identical). Rezolve code and claims are removed. The must-have now reads "a confidence score that decides commit now or wait": the confidence (P(only fit) × P(no correction still coming)) now drives the commit at 0.975, with identical results. Added a cap on wasted searches and a live voice demo (Speak button in the console, Chrome/Edge).

## Remaining (needs the team)
1. Post the questions about k=10 narrowing and the facet model in the Techfest Doubt portal (the official channel).
2. Record the video (`VIDEO_SCRIPT.md`).
3. Push to a public GitHub repo, then put the Drive folder (abstract, video, repo link) on the Techfest site. Only the team leader can submit.

Deadline: 30 Nov 2026, 23:59 IST.
