"""Anumaan Console: a small local web app over the same Agent class evaluate.py scores.

    python console/server.py            # then open http://127.0.0.1:8765

Standard library only. The console reads dev/stress data for replay and benchmarking; the agent
itself never does (it only sees words, exactly as under evaluate.py).
"""
from __future__ import annotations

import json
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "starter_kit" / "ps1-anticipatory-commerce"
STATIC = Path(__file__).resolve().parent / "static"
sys.path.insert(0, str(KIT))
sys.path.insert(0, str(ROOT / "anumaan"))

import evaluate                      # noqa: E402  (the official scorer)
import agent as anumaan              # noqa: E402
from search import load_catalogue    # noqa: E402

DATASETS = {
    "dev": ("dev.jsonl: the official development set", KIT / "dev.jsonl"),
    "stress": ("Unseen wording I: 600 generated requests", ROOT / "analysis" / "stress.jsonl"),
    "stress2": ("Unseen wording II: 600 generated requests", ROOT / "analysis" / "stress2.jsonl"),
}
POLICIES = {
    "tail": "Closing words only",
    "eager": "Anumaan (default)",
    "bold": "Bold: commit as a new phrase opens",
}
# The adjustable limit on wasted searches (the first search is free; each one after it is
# "wasted" and costs 0.02 under evaluate.py). None = no limit. The agent enforces it itself.
SEARCH_LIMITS = [None, 2, 1, 0]
CATALOGUE = {p["product_id"]: p for p in load_catalogue()}
_cache, _lock = {}, threading.Lock()


def load_requests(name):
    if name not in DATASETS:
        raise KeyError(name)
    key = ("requests", name)
    if key not in _cache:
        with open(DATASETS[name][1], encoding="utf-8") as fh:
            _cache[key] = [json.loads(line) for line in fh if line.strip()]
    return _cache[key]


def product(pid):
    p = CATALOGUE.get(pid)
    return anumaan.summary(p) if p else None


# words too common to be worth pointing out when a request names something the store doesn't sell
FILLER = set("""a an the i im i'm me my we you your it its is are was be to of for in on at by with and or but so
want need needs looking look get give show find buy have has do does please pls hi hello hey ok okay yeah yes yaa
some any one that this these those can could would like also just really very only if there here""".split())


def unknown_words(reading):
    """Content words the parser could not map to any catalogue value (display only)."""
    if reading is None:
        return []
    seen, out = set(), []
    for w in reading.unknown_words:
        w = w.strip(".,!?\"'").lower()
        if len(w) > 2 and w not in FILLER and not w.isdigit() and w not in seen:
            seen.add(w)
            out.append(w)
    return out


def run_trace(words, policy="eager", request=None, max_wasted=None):
    tools = evaluate.Tools()
    a = anumaan.Agent(tools, trigger=policy, max_wasted_searches=max_wasted)
    a.start(request["id"] if request else "live")
    commits = []
    for t, w in enumerate(words, 1):
        out = a.observe(w)
        if out and out.get("commit"):
            commits.append((t, out["commit"]))
    final = a.finish()
    rows, fin = a.trace[:-1], a.trace[-1]
    payload = {"words": words, "rows": rows, "final": fin, "policy": policy,
               "catalogue_size": len(CATALOGUE), "searches": tools.searches, "max_wasted": max_wasted,
               "unknown": unknown_words(a.reading)}
    if request:
        scored = evaluate.score_one(request, commits, final, tools.searches, None)
        payload["gold"] = {"id": request["id"], "tags": request.get("tags", []), "target": request["target"],
                           "target_product": product(request["target"]), "earliest": request.get("earliest"),
                           "filters": request.get("filters"), "score": round(100 * scored["score"], 1),
                           "correct": scored["correct"], "wrong_commits": scored["wrong_commits"],
                           "early_words": scored["early_words"]}
    return payload


def benchmark(name):
    key = ("bench", name)
    with _lock:
        if key in _cache:
            return _cache[key]
        reqs = load_requests(name)
        out = {"dataset": name, "label": DATASETS[name][0], "n": len(reqs), "policies": {}}
        base, _ = evaluate.run(evaluate.BaselineAgent, reqs)
        out["baseline"] = evaluate.summarise(base)
        for pol in POLICIES:
            res, per_word = evaluate.run(lambda tools, p=pol: anumaan.Agent(tools, trigger=p), reqs)
            s = evaluate.summarise(res)
            s["label"] = POLICIES[pol]
            s["commits"] = sum(len(r["commits"]) for r in res)
            s["latency_ms"] = 1000 * sum(per_word) / max(len(per_word), 1)
            ms = sorted(per_word)
            s["latency_p95_ms"] = 1000 * ms[int(.95 * (len(ms) - 1))] if ms else 0
            tags = sorted({t for r in res for t in r["tags"]}) + ["plain"]
            s["by_tag"] = {}
            for tag in tags:
                rows = [r for r in res if (tag in r["tags"]) or (tag == "plain" and not r["tags"])]
                b_rows = [r for r in base if (tag in r["tags"]) or (tag == "plain" and not r["tags"])]
                if rows:
                    t = evaluate.summarise(rows)
                    t["baseline_accuracy"] = evaluate.summarise(b_rows)["accuracy"]
                    s["by_tag"][tag] = t
            if pol == "eager":
                out["rows"] = [{"id": r["id"], "tags": r["tags"], "correct": r["correct"],
                                "wrong": r["wrong_commits"], "early": r["early_words"], "words": r["words"],
                                "oracle": r["oracle_share"], "score": round(100 * r["score"], 1)} for r in res]
            out["policies"][pol] = s
        _cache[key] = out
        return out


def search_limits(name):
    """The default agent scored under each limit on wasted searches."""
    key = ("limits", name)
    with _lock:
        if key in _cache:
            return _cache[key]
    reqs = load_requests(name)
    out = []
    for lim in SEARCH_LIMITS:
        res, _ = evaluate.run(lambda tools, m=lim: anumaan.Agent(tools, max_wasted_searches=m), reqs)
        s = evaluate.summarise(res)
        out.append({"limit": lim, "score": s["score"], "accuracy": s["accuracy"], "searches": s["searches"],
                    "wasted": s["wasted"], "wrong_commits": s["wrong_commits"], "early_share": s["early_share"],
                    "max_searches": max(r["searches"] for r in res)})
    out = {"dataset": name, "n": len(reqs), "limits": out}
    with _lock:
        _cache[key] = out
    return out


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(STATIC), **kw)

    def log_message(self, fmt, *args):
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path == "/api/meta":
                return self._json({"catalogue_size": len(CATALOGUE),
                                   "categories": sorted({p["category"] for p in CATALOGUE.values()}),
                                   "brands": sorted({p["brand"] for p in CATALOGUE.values()}),
                                   "thresholds": anumaan.POLICY_THRESHOLDS,
                                   "datasets": {k: v[0] for k, v in DATASETS.items() if v[1].exists()},
                                   "policies": POLICIES,
                                   "search_limits": SEARCH_LIMITS})
            if url.path == "/api/requests":
                reqs = load_requests(q.get("set", "dev"))
                return self._json([{"id": r["id"], "text": r["text"], "tags": r.get("tags", []),
                                    "n": len(r["words"]), "earliest": r.get("earliest")} for r in reqs])
            if url.path == "/api/benchmark":
                return self._json(benchmark(q.get("set", "dev")))
            if url.path == "/api/search-limits":
                return self._json(search_limits(q.get("set", "dev")))
        except KeyError as e:
            return self._json({"error": f"unknown dataset {e}"}, 404)
        if url.path in ("/", ""):
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self):
        url = urlparse(self.path)
        length = int(self.headers.get("Content-Length", 0) or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._json({"error": "bad json"}, 400)
        if url.path == "/api/trace":
            policy = body.get("policy", "eager")
            if policy not in POLICIES:
                return self._json({"error": "unknown policy"}, 400)
            mw = body.get("max_wasted")
            if mw not in SEARCH_LIMITS:
                return self._json({"error": "unknown search limit"}, 400)
            if body.get("id"):
                reqs = {r["id"]: r for r in load_requests(body.get("set", "dev"))}
                req = reqs.get(body["id"])
                if not req:
                    return self._json({"error": "unknown request"}, 404)
                return self._json(run_trace(req["words"], policy, req, mw))
            words = str(body.get("text", "")).split()[:60]
            if not words:
                return self._json({"error": "empty request"}, 400)
            return self._json(run_trace(words, policy, max_wasted=mw))
        return self._json({"error": "not found"}, 404)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Anumaan Console on http://127.0.0.1:{port}")
    def warm():   # the ledger's numbers, computed once in the background
        benchmark("dev")
        for name in DATASETS:
            if DATASETS[name][1].exists():
                search_limits(name)
    threading.Thread(target=warm, daemon=True).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
