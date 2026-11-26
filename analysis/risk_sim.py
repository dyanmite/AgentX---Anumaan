"""Offline analysis only (reads dev.jsonl + catalogue directly; never used at run time).
For every request and word t: is the parse at t unique in the catalogue, and is that
product the final target? Tells us how risky each kind of early-commit trigger is."""
import json, sys, collections as C
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "anumaan")); sys.path.insert(0, str(ROOT / "starter_kit/ps1-anticipatory-commerce"))
import nlu, agent
from search import load_catalogue
sys.stdout.reconfigure(encoding="utf-8")
cat = load_catalogue(); vocab, _ = agent._shared()
dev = [json.loads(l) for l in open(ROOT / "starter_kit/ps1-anticipatory-commerce/dev.jsonl", encoding="utf-8")]
VALUE_ROLES = {"category", "colour", "size", "brand", "max_price"}
stats = C.defaultdict(lambda: [0, 0, 0.0])   # trigger -> [n_commits, n_wrong, sum_earliness_if_right]
examples = C.defaultdict(list)
for d in dev:
    w = d["words"]; n = len(w); seen = set()
    for t in range(1, n + 1):
        r = nlu.parse(w[:t], vocab)
        if r.open or len(r.filled()) < 2:
            continue
        c = [p for p in cat if agent.matches(p, r.slots, r.exclusions)]
        if len(c) != 1:
            continue
        role = r.roles.get(t, "other")
        last = w[t - 1].lower().strip(".,?!")
        if r.tail: trig = "tail"
        elif role in VALUE_ROLES and role != "max_price": trig = "value_word"
        elif role == "max_price": trig = "price_word"
        elif role in ("correction", "negated"): trig = "correction_word"
        elif role == "late": trig = "late_cue"
        else: trig = "other:" + last
        key = trig if not trig.startswith("other:") else "other"
        if key in seen: continue
        seen.add(key)
        ok = c[0]["product_id"] == d["target"]
        s = stats[key]; s[0] += 1; s[1] += (not ok); s[2] += (n - t) / n if ok else 0
        if not ok: examples[key].append(" ".join(w[:t]) + " [C] " + " ".join(w[t:]))
        if trig.startswith("other:"): stats[trig][0] += 1; stats[trig][1] += (not ok)
print(f"{'trigger':28} commits wrong  wrong%  mean_earliness_if_right")
for k, (a, b, e) in sorted(stats.items(), key=lambda x: -x[1][0]):
    if a >= 3 or b: print(f"{k:28} {a:6} {b:5} {100*b/max(a,1):6.1f}%  {e/max(a-b,1):.3f}")
for k, ex in examples.items():
    print("==", k); [print("   ", x) for x in ex[:12]]
