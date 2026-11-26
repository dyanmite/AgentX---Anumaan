"""Agent-level checks: the confidence score decides the commit, and the wasted-search cap holds.
Run:  python tests/test_agent.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "starter_kit" / "ps1-anticipatory-commerce"
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(ROOT / "anumaan"))
import agent      # noqa: E402
import evaluate   # noqa: E402

REQS = [json.loads(l) for l in open(KIT / "dev.jsonl", encoding="utf-8")]
fails = 0


def check(ok, msg):
    global fails
    if not ok:
        fails += 1
        print("FAIL", msg)


# 1. every commit is made at a confidence at or above the threshold, and never below it
n_commits = 0
for policy in ("tail", "eager", "bold"):
    a = agent.Agent(evaluate.Tools(), trigger=policy)
    for req in REQS:
        a.start(req["id"])
        for w in req["words"]:
            out = a.observe(w) or {}
            if "commit" in out:
                n_commits += 1
                check(out["confidence"] >= a.threshold, f"{policy} {req['id']}: committed at {out['confidence']}")
        a.finish()

# 2. the policies are thresholds on one confidence scale, in order of boldness
t = agent.POLICY_THRESHOLDS
check(t["bold"] < t["eager"] < t["tail"], "policy thresholds out of order")
check(agent.STABILITY["value just given"] < t["bold"], "bold must never commit right after a value")

# 3. the wasted-search cap holds on every request
for cap in (0, 1):
    res, _ = evaluate.run(lambda tools, c=cap: agent.Agent(tools, max_wasted_searches=c), REQS)
    check(max(r["wasted"] for r in res) <= cap, f"cap {cap} exceeded")

# 4. the default agent: 0 wrong commits, full accuracy on dev
res, _ = evaluate.run(lambda tools: agent.Agent(tools), REQS)
s = evaluate.summarise(res)
check(s["accuracy"] == 1.0, f"dev accuracy {s['accuracy']}")
check(s["wrong_commits"] == 0, "a wrong commit on dev")
check(n_commits > 300, f"only {n_commits} commits checked")

print(f"agent checks: {'all passed' if not fails else f'{fails} failed'}")
sys.exit(1 if fails else 0)
