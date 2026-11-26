"""Offline analysis: risk of committing at a word that *opens a new phrase* (price cue,
"from", "by", "in", ...) when everything said before it already pins down one product."""
import json, sys, collections as C
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "anumaan")); sys.path.insert(0, str(ROOT / "starter_kit/ps1-anticipatory-commerce"))
import nlu, agent, lexicon as L
from search import load_catalogue
sys.stdout.reconfigure(encoding="utf-8")
cat = load_catalogue(); vocab, _ = agent._shared()
dev = [json.loads(l) for l in open(ROOT / "starter_kit/ps1-anticipatory-commerce/dev.jsonl", encoding="utf-8")]
PRICE_START = {s[0] for s in L.PRICE_PREFIX_CUES}
INTRO = {"from", "by", "in", "only", "size", "colour", "color", "brand"}
st = C.Counter(); wrong_ex = []; gain = 0.0
for d in dev:
    w = d["words"]; n = len(w)
    for t in range(2, n + 1):
        prev = nlu.parse(w[:t - 1], vocab)
        if prev.open or len(prev.filled()) < 2:
            continue
        tok = w[t - 1].lower().strip(".,?!")
        kind = "price_cue" if tok in PRICE_START else "intro" if tok in INTRO else None
        if not kind:
            continue
        brk = w[t - 2].rstrip()[-1:] in ".!?"
        c = [p for p in cat if agent.matches(p, prev.slots, prev.exclusions)]
        if len(c) != 1:
            continue
        ok = c[0]["product_id"] == d["target"]
        key = kind + ("_after_period" if brk else "")
        st[key, ok] += 1
        if not ok: wrong_ex.append(f"[{key}] " + " ".join(w[:t]) + " [C] " + " ".join(w[t:]))
        break
for k in sorted({k for k, _ in st}):
    a, b = st[k, True], st[k, False]
    print(f"{k:22} right {a:4}  wrong {b:3}  wrong% {100*b/max(a+b,1):.1f}")
print("\n".join(wrong_ex))
