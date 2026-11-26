"""Anumaan: an anticipatory shopping agent.

    cd starter_kit/ps1-anticipatory-commerce
    python evaluate.py --agent ../../anumaan/agent.py

Per word:
  1. parse the words so far into filter slots (nlu.parse): corrections, negations,
     unfinished numbers and late constraints are handled by re-reading the whole prefix;
  2. look up candidates. Every product lookup is a counted search. Once a search has
     returned fewer than k products, its result list is *complete*, so later words that only
     narrow the filters are applied to that list locally with no new search;
  3. score a confidence and commit when it clears the threshold (0.975 by default):
        confidence = P(the top candidate is the only fit) x P(no correction is still coming)
     The first factor is exact: 1 when exactly one product fits everything heard, from a
     complete search. The second is measured on dev by where the last word sits (STABILITY):
     0.99 after a closing word ("for my dad", "please", "chahiye"), 0.906 right after a value.
     Extra words can only add constraints, so a unique match cannot be overturned by them:
     only a correction can, and corrections arrive before the closing tail.
finish(): the final answer is checked against the whole request; it never depends on the
early commit being right.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import lexicon  # noqa: E402
import nlu  # noqa: E402

try:                                    # evaluate.py puts the starter kit on sys.path
    from search import load_catalogue   # noqa: E402
except ImportError:                     # running from elsewhere (console, tests)
    KIT = HERE.parent / "starter_kit" / "ps1-anticipatory-commerce"
    sys.path.insert(0, str(KIT))
    from search import load_catalogue   # noqa: E402

SLOTS = nlu.SLOTS
_VOCAB = None
_FACETS = None


def _shared():
    """Vocabulary and facet statistics, built once from catalogue.csv (no product ids kept)."""
    global _VOCAB, _FACETS
    if _VOCAB is None:
        rows = load_catalogue()
        _VOCAB = nlu.Vocab(rows)
        _FACETS = FacetModel(rows)
    return _VOCAB, _FACETS


class FacetModel:
    """How many products a filter set is likely to match, from per-category value frequencies.

    Used only to decide *whether a search is worth running yet*; it never names a product.
    """

    def __init__(self, rows):
        self.total = len(rows)
        self.by_cat = {}
        for p in rows:
            c = self.by_cat.setdefault(p["category"], {"n": 0, "colour": {}, "size": {}, "brand": {}, "prices": []})
            c["n"] += 1
            for f in ("colour", "size", "brand"):
                c[f][p[f]] = c[f].get(p[f], 0) + 1
            c["prices"].append(p["price"])

    def estimate(self, slots):
        cat = slots.get("category")
        cats = list(cat) if isinstance(cat, frozenset) else [cat] if cat else list(self.by_cat)
        est = 0.0
        for c in cats:
            st = self.by_cat.get(c)
            if not st:
                continue
            e = float(st["n"])
            for f in ("colour", "size", "brand"):
                v = slots.get(f)
                if v is not None:
                    e *= st[f].get(v, 0) / st["n"]
            mp = slots.get("max_price")
            if mp is not None:
                e *= sum(1 for x in st["prices"] if x <= mp) / st["n"]
            est += e
        return est


def matches(p, slots, exclusions):
    for f in ("category", "colour", "size", "brand"):
        v = slots.get(f)
        if v is None:
            continue
        pv = p[f]
        if isinstance(v, frozenset):
            if pv not in v:
                return False
        elif pv.lower() != str(v).lower():
            return False
    mp = slots.get("max_price")
    if mp is not None and p["price"] > mp:
        return False
    for f, vals in exclusions.items():
        if f in ("category", "colour", "size", "brand") and p[f] in vals:
            return False
    return True


def summary(p):
    return {k: p[k] for k in ("product_id", "title", "brand", "category", "colour", "size", "price")}


# P(no correction is still coming), by where the last word sits. Measured on dev.jsonl
# (analysis/risk_sim.py, analysis/cue_risk.py): committing right after a value word was wrong
# 9.4% of the time, as a new phrase opens ~5%, after a closing or neutral word 0 of 182
# (rule of three: < 1.65% at 95% confidence).
STABILITY = {
    "closing word": 0.99,        # "for my dad", "please", "chahiye"
    "neutral word": 0.98,        # a word that carries no filter and opens nothing
    "new phrase": 0.95,          # "...small, below"
    "value just given": 0.906,   # "...size nine"
    "still speaking": 0.5,       # unfinished number, dangling cue, phrase that may grow
}
POLICY_THRESHOLDS = {"tail": 0.985, "eager": 0.975, "bold": 0.94}


class Agent:
    """The class evaluate.py loads."""

    def __init__(self, tools, k=10, search_when_estimate_below=12.0, trigger="eager",
                 commit_threshold=None, max_wasted_searches=None):
        self.tools = tools
        self.k = k
        self.search_threshold = search_when_estimate_below
        self.vocab, self.facets = _shared()
        # The commit decision: commit when confidence >= threshold. The policies are just
        # thresholds on the measured stability scale (see STABILITY):
        #   "tail"  0.985  closing words only
        #   "eager" 0.975  closing or neutral words (default, 0 wrong commits measured)
        #   "bold"  0.94   also as a new phrase opens: earlier, but measurably riskier
        self.trigger = trigger
        self.threshold = commit_threshold if commit_threshold is not None else POLICY_THRESHOLDS[trigger]
        # Optional cap on wasted searches (searches beyond the first) spent on anticipation.
        # None = no cap. The final check in finish() may still search so the answer stays right.
        self.max_wasted_searches = max_wasted_searches
        self.trace_enabled = True

    # ------------------------------------------------------------------ harness API
    def start(self, request_id):
        self.request_id = request_id
        self.words = []
        self.cache = []          # [(search_filters, results, complete)]
        self.committed = None
        self.commit_word = None
        self.commit_broken = False
        self.n_searches = 0
        self.trace = []
        self.reading = None
        self.prev_slots = None
        self.prev_settled = False

    def observe(self, word):
        self.words.append(word)
        r = nlu.parse(self.words, self.vocab)
        self.reading = r
        searched = False
        cands = self._candidates(r)
        est = self.facets.estimate(r.slots)
        enough = len(r.filled()) >= 2 and (r.slots["category"] is not None or r.slots["brand"] is not None)

        # a correction arrived after we committed: our shown product no longer fits
        if self.committed and cands is not None and all(c["product_id"] != self.committed for c in cands):
            self.commit_broken = True

        # How likely is it that no correction is still coming? Measured by what the last word was.
        stability, stage = self._stability(r)
        self.stage = stage
        gate_settled = not r.open or stage == "new phrase"
        gate_tail = stability >= self.threshold
        self.prev_slots, self.prev_settled = dict(r.slots), not r.open
        commit_now = None
        # Extra words only narrow a unique match, so its confidence is the stability. Search only
        # when that confidence could clear the bar.
        if stability >= self.threshold and enough and not self.commit_broken:
            if cands is None and est <= self.search_threshold and self._may_search():
                found = self._search(r)
                searched = True
                # only a complete result list can prove uniqueness
                cands = found if self.last_complete else None
            if cands is not None and len(cands) == 1 and cands[0]["product_id"] != self.committed:
                if self.committed is None:
                    commit_now = cands[0]["product_id"]
                    self.committed = commit_now
                    self.commit_word = len(self.words)

        unique = cands is not None and len(cands) == 1
        conf = self._confidence(r, cands, stability, est)
        out = {"filters": r.flat(), "confidence": conf}
        if commit_now:
            out["commit"] = commit_now
        if self.trace_enabled:
            self.trace.append(self._trace_row(r, cands, est, searched, commit_now, unique, gate_tail, gate_settled, enough, conf))
        return out

    def finish(self):
        r = nlu.parse(self.words, self.vocab) if self.words else None
        if r is None:
            return self.committed
        cands = self._candidates(r)
        how = "verified against the complete candidate list (no new search)"
        if cands is None or len(cands) == 0:
            if cands is None and self._may_search():
                cands = self._search(r, query=self._query(r))
                how = "final search with the full request"
            elif cands is None:
                cands = self._cached_pool(r, only_matching=True)
                how = "search budget used up: best fit among products already seen"
            if not cands:
                cands = self._rescue(r)
                how = "rescue search: some words did not parse into catalogue values"
        final = None
        if cands and final is None:
            final = cands[0] if len(cands) == 1 else self._rank(cands, r)[0]
            if len(cands) > 1:
                many = f"{len(cands)} or more" if not (self.cache and self.cache[-1][2]) else str(len(cands))
                how += f"; {many} products fit, picked the best keyword match"
        final_id = final["product_id"] if final else self.committed
        if self.trace_enabled:
            self.trace.append({"final": final_id, "how": how, "product": summary(final) if final else None,
                               "searches": self.n_searches, "committed": self.committed,
                               "commit_word": self.commit_word, "commit_held": final_id == self.committed})
        return final_id

    def _neutral_word(self, r):
        """The last word carries no filter, opens nothing and is not a hesitation: the shopper
        has moved past the value they just gave. Corrections attach to a value, so they come
        right after it or after a sentence break, never after a neutral word like this."""
        role = r.roles.get(len(self.words), "other")
        if role not in ("other", "tail"):
            return False
        t = r.last_text
        if t in lexicon.HESITATION_WORDS:
            return False
        if t == "for":
            # "for under 2k" opens a price; once the budget is known, "for" opens the tail
            return r.slots.get("max_price") is not None
        return t not in lexicon.NON_TAIL_OPENERS

    # ------------------------------------------------------------------ searching
    def _search_filters(self, r):
        f = {}
        for s in ("category", "colour", "size", "brand"):
            v = r.slots.get(s)
            if v is not None and not isinstance(v, frozenset):
                f[s] = v
        if r.slots.get("max_price") is not None:
            f["max_price"] = r.slots["max_price"]
        return f

    def _query(self, r):
        return " ".join(w for w in self.words)

    def _search(self, r, query="", k=None, filters=None):
        k = k or self.k
        filters = self._search_filters(r) if filters is None else filters
        results = self.tools.search(query=query, filters=filters, k=k)
        self.n_searches += 1
        complete = len(results) < k
        self.cache.append((dict(filters), results, complete))
        self.last_complete = complete
        return [p for p in results if matches(p, r.slots, r.exclusions)]

    def _candidates(self, r):
        """Exact candidate list for the current reading from a complete cached search, else None."""
        want = self._search_filters(r)
        for filters, results, complete in reversed(self.cache):
            if not complete:
                continue
            ok = True
            for key, v in filters.items():
                if key == "max_price":
                    if want.get("max_price") is None or want["max_price"] > v:
                        ok = False
                elif want.get(key) != v:
                    ok = False
            if ok:
                return [p for p in results if matches(p, r.slots, r.exclusions)]
        return None

    def _rescue(self, r):
        """Some value did not match the catalogue. One broad search, then score every product
        by how many of the heard filters it satisfies (category > brand > colour > size > price)."""
        base = {}
        cat = r.slots.get("category")
        if cat is not None and not isinstance(cat, frozenset):
            base["category"] = cat
        pool = []
        if self._may_search():
            self._search(r, query=self._query(r), k=60, filters=base)
            pool = list(self.cache[-1][1])
        if not pool and base and self._may_search():
            self._search(r, query=self._query(r), k=60, filters={})
            pool = list(self.cache[-1][1])
        if not pool:
            pool = self._cached_pool(r)
        if not pool:
            return []
        weights = {"category": 5, "brand": 4, "colour": 3, "size": 2}
        def score(p):
            s = 0
            for f, w in weights.items():
                v = r.slots.get(f)
                if v is None:
                    continue
                if isinstance(v, frozenset):
                    s += w if p[f] in v else 0
                elif p[f].lower() == str(v).lower():
                    s += w
            mp = r.slots.get("max_price")
            if mp is not None and p["price"] <= mp:
                s += 1
            return s
        best = max(score(p) for p in pool)
        top = [p for p in pool if score(p) == best]
        uniq = {p["product_id"]: p for p in top}
        return self._rank(list(uniq.values()), r)

    def _rank(self, cands, r):
        words = set(re.findall(r"[a-z0-9]+", " ".join(self.words).lower()))
        def key(p):
            text = " ".join(str(p[f]) for f in ("title", "brand", "category", "colour", "size", "description"))
            overlap = len(words & set(re.findall(r"[a-z0-9]+", text.lower())))
            return (-overlap, p["price"])
        return sorted(cands, key=key)

    # ------------------------------------------------------------------ reporting
    def _stability(self, r):
        """P(no correction is still coming), from where the last word sits (STABILITY)."""
        if not r.open:
            if r.tail:
                return STABILITY["closing word"], "closing word"
            if self._neutral_word(r):
                return STABILITY["neutral word"], "neutral word"
            return STABILITY["value just given"], "value just given"
        if self.prev_settled and r.slots == self.prev_slots \
                and r.open_reason in ("value announced", "phrase continues", "cue may continue") \
                and r.last_text not in lexicon.HESITATION_WORDS:
            return STABILITY["new phrase"], "new phrase"
        return STABILITY["still speaking"], "still speaking"

    def _cached_pool(self, r, only_matching=False):
        seen = {}
        for _, results, _ in self.cache:
            for p in results:
                seen[p["product_id"]] = p
        pool = list(seen.values())
        return [p for p in pool if matches(p, r.slots, r.exclusions)] if only_matching else pool

    def _may_search(self):
        if self.max_wasted_searches is None:
            return True
        return self.n_searches <= self.max_wasted_searches

    def _confidence(self, r, cands, stability, est):
        """Confidence that committing to the top candidate now would be right:
        P(it is the only fit) x P(no correction is still coming).
        P(only fit) is exact once a complete search has run (1 / number of fits); before that it
        is estimated from the catalogue's facet statistics."""
        if cands is not None and len(cands) == 1:
            return stability
        if cands:
            return round(stability / len(cands), 3)
        if not r.filled():
            return 0.0
        return round(stability / max(1.0, est), 3)

    def _trace_row(self, r, cands, est, searched, commit_now, unique, tail, settled, enough, conf):
        return {
            "t": len(self.words),
            "word": self.words[-1],
            "roles": {str(k): v for k, v in r.roles.items()},
            "slots": {s: (sorted(v) if isinstance(v, frozenset) else v) for s, v in r.slots.items()},
            "exclusions": {s: sorted(v) for s, v in r.exclusions.items()},
            "history": _slot_history(r),
            "events": r.events,
            "open": r.open,
            "open_reason": r.open_reason,
            "estimate": round(est, 2),
            "searched": searched,
            "searches": self.n_searches,
            "candidates": [summary(p) for p in (cands or [])[:8]],
            "candidate_count": None if cands is None else len(cands),
            "gate": {"filters": enough, "unique": unique, "settled": settled, "tail": tail},
            "commit": commit_now,
            "committed": self.committed,
            "commit_broken": self.commit_broken,
            "confidence": conf,
            "threshold": self.threshold,
            "stage": self.stage,
        }


def _slot_history(r):
    """Every mention of every slot, in order, with the words it came from and whether it is
    the value in force now (the console strikes through the ones a correction replaced)."""
    hist = {s: [] for s in SLOTS}
    for m in r.mentions:
        v = sorted(m.value) if isinstance(m.value, frozenset) else m.value
        cur = r.slots.get(m.slot)
        cur = sorted(cur) if isinstance(cur, frozenset) else cur
        hist[m.slot].append({"value": v, "negated": m.negated, "words": [m.w0, m.w1],
                             "current": (not m.negated) and v == cur})
    return hist
