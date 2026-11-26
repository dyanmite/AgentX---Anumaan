# AgentX (Techfest IIT Bombay 2026-27, sponsored by Rezolve AI) — Challenge 1: Anticipatory Commerce

Today: 2026-11-22. Round 1 deadline: 2026-11-30 (8 days). Finals at IIT Bombay 16-18 Dec 2026 (live demo, 10 min pitch + 5 min Q&A).
Team: up to 4 students with strong ML-infra / LLMOps skills (think "a TrueFoundry-style team": model serving, AI gateways, routing, observability, cost/latency engineering).

## Problem (verbatim essentials)
Shopping requests arrive ONE WORD AT A TIME. Build an agent that predicts the shopper's filters
(category, colour, size, budget, brand) from the words so far, runs searches early, and decides when
to COMMIT to a product. Find the right product as early as possible, and never commit to the wrong one.
Text only. Any model allowed. MUST use at least one Rezolve Labs capability.

Starter kit: catalogue.csv (~1,000 products: category, colour, size, price, brand); search.py (simple local
search); dev.jsonl (~300 requests revealed word by word with correct filters + target product; dev only);
evaluate.py (scoring script + a baseline that waits for the full request then searches).
(We have NOT yet seen the starter kit files — exact formats/target definition unknown.)

Rezolve Labs capabilities (metered by credits): Semantic product search (search by meaning; can serve early
searches on partial requests); Conversational product finder (tool the agent calls mid-conversation; suited
to commit-or-wait); Managed knowledge retrieval (knowledge base filled with product catalogue); Live
transcription over WebSocket (stretch: voice demo).

MUST HAVE:
- Filter prediction from partial request, with a confidence score deciding "commit now" vs "wait for more words"
- Early search runs, checked against the full request before an answer is final
- Handling of mid-request corrections ("black — no wait, white") and constraints added late
- Use of >=1 Rezolve Labs capability, identified in the architecture note
STRETCH: Hindi–English code-mixed requests (small set included); voice demo with any STT; tunable limit on wasted searches per request.

SCORING on hidden ~300 requests: Earliness (words before end the correct product was committed);
Accuracy must not fall below baseline; Wrong commits HEAVILY penalised (target zero); Wasted searches per request.

JUDGING (100 pts; final = 30% Round1 + 70% Round2): Benchmark 25 | Technical depth 20 (code + 1-page
architecture note) | Robustness 15 (corrections & late constraints; live jury tests in finals) | Innovation 15 |
Feasibility, cost & scale 15 (impact, cost estimate; finals: latency & cost numbers) | Presentation 10.
Round 1 deliverables: abstract <=500 words (impact, cost estimate, innovation, build summary), 3-min demo video,
code repo + outputs on public dev set, list of Rezolve capabilities used.
