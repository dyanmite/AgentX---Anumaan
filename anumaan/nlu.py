"""Incremental request understanding for Anumaan.

`parse(words, vocab)` reads the words heard so far and returns a `Reading`:
the current value of every filter slot, values the shopper ruled out, whether a value is
still being spoken ("open"), and whether the request has moved into its closing tail
("for my dad", "please", "chahiye").

The parser is deterministic and re-reads the whole prefix on every word (requests are short,
this takes well under a millisecond). Re-reading makes corrections exact: "black, no wait,
white" simply ends with white as the last positive mention of colour.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import lexicon as L

SLOTS = ("category", "colour", "size", "brand", "max_price")
BREAK_STRONG = ".!?"


# ------------------------------------------------------------------------------------------
# Vocabulary (built once from the catalogue's distinct values + lexicon.py)
# ------------------------------------------------------------------------------------------
class Vocab:
    def __init__(self, catalogue_rows):
        self.categories = sorted({p["category"] for p in catalogue_rows})
        self.colours = sorted({p["colour"] for p in catalogue_rows})
        self.brands = sorted({p["brand"] for p in catalogue_rows})
        self.sizes = sorted({p["size"] for p in catalogue_rows if p["size"]})
        self.numeric_sizes = {s for s in self.sizes if s.isdigit()}
        self.sizes_by_category = {}
        for p in catalogue_rows:
            self.sizes_by_category.setdefault(p["category"], set())
            if p["size"]:
                self.sizes_by_category[p["category"]].add(p["size"])

        self.phrases = {}   # tuple(tokens) -> (slot, value)
        def add(phrase, slot, value):
            key = tuple(phrase.lower().split())
            old = self.phrases.get(key)
            if old and old != (slot, value):
                raise ValueError(f"lexicon conflict for {phrase!r}: {old} vs {(slot, value)}")
            self.phrases[key] = (slot, value)

        for cat, phrases in L.CATEGORY_PHRASES.items():
            assert cat in self.categories, cat
            add(cat, "category", cat)
            for ph in phrases:
                add(ph, "category", cat)
        for cats, phrases in L.AMBIGUOUS_CATEGORY_PHRASES.items():
            for ph in phrases:
                add(ph, "category", frozenset(cats))
        for col, phrases in L.COLOUR_PHRASES.items():
            assert col in self.colours, col
            add(col, "colour", col)
            for ph in phrases:
                add(ph, "colour", col)
        for size, phrases in L.SIZE_PHRASES.items():
            for ph in phrases:
                add(ph, "size", size)
        for brand in self.brands:
            add(brand, "brand", brand)
            add(brand.replace(" ", ""), "brand", brand)
        missing = set(self.categories) - set(L.CATEGORY_PHRASES)
        assert not missing, f"categories without phrases: {missing}"
        self.max_len = max(len(k) for k in self.phrases)
        self.prefixes = {}
        for key, val in self.phrases.items():
            for n in range(1, len(key)):
                self.prefixes.setdefault(key[:n], set()).add(val)
        self.brand_tokens = {b.lower(): b for b in self.brands if " " not in b and len(b) >= 6}


# ------------------------------------------------------------------------------------------
# Tokens
# ------------------------------------------------------------------------------------------
@dataclass
class Tok:
    text: str
    raw: str
    word: int          # 1-based index into the request's words
    brk: str = ""      # punctuation that followed the token: "", ",", "."
    currency: bool = False


_ABBREV = {"rs.", "no.", "nos.", "approx.", "max.", "min.", "inr.", "mr.", "st."}
_CUR_PREFIX = re.compile(r"^(rs\.?|₹|inr)(\d[\d,]*(?:\.\d+)?k?)$")
_CUR_SUFFIX = re.compile(r"^(\d[\d,]*(?:\.\d+)?k?)(rs\.?|/-|₹|inr)$")


def tokenize(words):
    toks = []
    for i, w in enumerate(words, 1):
        s = w.strip().lower().strip("\"'“”‘’()[]{}")
        if s in {"-", "--", "—", "–", "…", "...", ""}:
            if toks:
                toks[-1].brk = toks[-1].brk or ","
            continue
        brk = ""
        if s in _ABBREV:                      # "Rs." / "no." are not sentence ends
            s = s[:-1]
        while s and s[-1] in ".,!?;:…—–-":
            c = s[-1]
            s = s[:-1]
            if c in ".!?…":
                brk = "."
            elif not brk:
                brk = ","
        s = s.lstrip("—–-")
        if not s:
            if toks:
                toks[-1].brk = toks[-1].brk or brk or ","
            continue
        cur = False
        m = _CUR_PREFIX.match(s) or None
        if m:
            s, cur = m.group(2), True
        else:
            m = _CUR_SUFFIX.match(s)
            if m:
                s, cur = m.group(1), True
        if s.startswith("₹"):
            s, cur = s[1:], True
        toks.append(Tok(s, w, i, brk, cur))
    return toks


# ------------------------------------------------------------------------------------------
# Reading
# ------------------------------------------------------------------------------------------
@dataclass
class Mention:
    slot: str
    value: object
    start: int            # token index (inclusive)
    end: int              # token index (exclusive)
    negated: bool = False
    pending_negation: bool = False
    fuzzy: bool = False
    w0: int = 0           # first word (1-based) of the mention
    w1: int = 0           # last word


@dataclass
class Reading:
    slots: dict
    exclusions: dict
    mentions: list
    roles: dict                 # word index -> role
    events: list                # (word index, kind, detail)
    open: bool
    open_reason: str
    tail: bool
    last_word: int
    unknown_words: list = field(default_factory=list)
    last_text: str = ""

    def filled(self):
        return [s for s in SLOTS if self.slots.get(s) is not None]

    def flat(self):
        out = {}
        for s in SLOTS:
            v = self.slots.get(s)
            out[s] = None if isinstance(v, frozenset) else v
        return out


def _number_token(t):
    """Classify a token for number parsing. Returns (kind, value) or None."""
    s = t.text
    if re.fullmatch(r"\d{1,3}(,\d{2,3})+|\d+", s):
        return ("digit", int(s.replace(",", "")))
    m = re.fullmatch(r"(\d+(?:\.\d+)?)k", s)
    if m:
        return ("kilo", float(m.group(1)) * 1000)
    if re.fullmatch(r"\d+\.\d+", s):
        return ("digit", float(s))
    if s in L.EN_UNITS:
        return ("unit", L.EN_UNITS[s])
    if s in L.HI_UNITS:
        return ("unit", L.HI_UNITS[s])
    if s in L.HUNDRED_WORDS:
        return ("hundred", 100)
    if s in L.THOUSAND_WORDS:
        return ("thousand", 1000)
    if s in L.LAKH_WORDS:
        return ("lakh", 100000)
    if s in L.FRACTION_PREFIX:
        return ("fprefix", L.FRACTION_PREFIX[s])
    if s in L.FRACTION_WHOLE:
        return ("fwhole", L.FRACTION_WHOLE[s])
    return None


_MULT = {"hundred", "thousand", "lakh"}


def _match_seq(toks, i, seqs):
    """Return the length of the longest cue sequence starting at token i, else 0."""
    best = 0
    for seq in seqs:
        n = len(seq)
        if i + n <= len(toks) and tuple(t.text for t in toks[i:i + n]) == seq:
            if all(not toks[j].brk for j in range(i, i + n - 1)):
                best = max(best, n)
    return best


def _ends_with_seq(toks, end, seqs, gap_words=frozenset()):
    """Does a cue sequence end right before token index `end` (allowing gap words)?"""
    j = end
    while j > 0 and toks[j - 1].text in gap_words and not toks[j - 1].brk:
        j -= 1
    for seq in seqs:
        n = len(seq)
        if j - n >= 0 and tuple(t.text for t in toks[j - n:j]) == seq:
            if all(not toks[k].brk for k in range(j - n, j)):
                return True
    return False


def parse(words, vocab):
    toks = tokenize(words)
    n = len(toks)
    consumed = [False] * n
    mentions = []
    roles = {}
    events = []

    # ---- 1. Cue sequences (marked first so they are never read as values) -----------------
    cue_role = [None] * n
    i = 0
    while i < n:
        m = _match_seq(toks, i, L.CORRECTION_CUES)
        # "no" followed by "more than" is a price cue, not a correction
        if m and toks[i].text == "no" and _match_seq(toks, i, [("no", "more", "than")]):
            m = 0
        if m and toks[i].text == "not" and _match_seq(toks, i, [("not", "that")]) == 0:
            m = 0
        if m:
            for j in range(i, i + m):
                cue_role[j] = "correction"
            events.append((toks[i].word, "correction", " ".join(t.text for t in toks[i:i + m])))
            i += m
            continue
        m = _match_seq(toks, i, L.LATE_CONSTRAINT_CUES)
        if m:
            for j in range(i, i + m):
                cue_role[j] = "late"
            events.append((toks[i].word, "late", " ".join(t.text for t in toks[i:i + m])))
            i += m
            continue
        i += 1

    # ---- 2. Phrase mentions (longest match, never across a strong break) ----------------
    i = 0
    while i < n:
        if cue_role[i] == "correction" and toks[i].text not in ("i",):
            i += 1
            continue
        hit = None
        for ln in range(min(vocab.max_len, n - i), 0, -1):
            if any(toks[j].brk for j in range(i, i + ln - 1)):
                continue
            key = tuple(t.text for t in toks[i:i + ln])
            if key in vocab.phrases:
                hit = (ln, vocab.phrases[key])
                break
        if hit:
            ln, (slot, value) = hit
            # bare "s"/"m"/"l" only count as sizes when they stand alone
            mentions.append(Mention(slot, value, i, i + ln))
            for j in range(i, i + ln):
                consumed[j] = True
                cue_role[j] = None
            i += ln
            continue
        # light fuzzy match for brand names (fictional brands, typed or transcribed)
        t = toks[i].text
        if len(t) >= 6 and t not in vocab.phrases and _number_token(toks[i]) is None:
            for bt, brand in vocab.brand_tokens.items():
                if _edit1(t, bt):
                    mentions.append(Mention("brand", brand, i, i + 1, fuzzy=True))
                    consumed[i] = True
                    break
        i += 1

    # ---- 3. Numbers: runs of number tokens on unconsumed positions -----------------------
    i = 0
    while i < n:
        if consumed[i] or cue_role[i] == "correction" or _number_token(toks[i]) is None:
            i += 1
            continue
        j = i
        run = []
        while j < n and not consumed[j]:
            nt = _number_token(toks[j])
            if nt is None:
                # bridge words: "one thousand and five hundred", "a thousand"
                if toks[j].text in ("and", "a") and run and j + 1 < n and _number_token(toks[j + 1]):
                    j += 1
                    continue
                break
            if run and not _can_follow(run[-1][1], nt):
                break                       # "6,000 7 UK" and "ek chhe number" are two numbers
            if run and nt[0] in ("unit", "digit") and j + 1 < n and toks[j + 1].text in L.SIZE_SUFFIX_CUES                     and not toks[j].brk:
                break                       # "six thousand aath number": the size starts a new number
            run.append((j, nt))
            if toks[j].brk:
                j += 1
                break
            j += 1
        if not run:
            i += 1
            continue
        start, end = run[0][0], run[-1][0] + 1
        kinds = [k for _, (k, _) in run]
        strong = any(k in ("digit", "kilo", "hundred", "thousand", "lakh", "fwhole", "fprefix") for k in kinds)
        all_weak = all(toks[p].text in L.WEAK_NUMBER_WORDS for p, _ in run)
        value = _run_value(run)
        at_end = end == n and not toks[end - 1].brk
        cls = _classify_number(toks, start, end, value, strong or not all_weak, vocab, any(toks[p].currency for p, _ in run))
        if cls:
            slot, val = cls
            mentions.append(Mention(slot, val, start, end, pending_negation=at_end))
            for p in range(start, end):
                consumed[p] = True
        elif at_end and (strong or not all_weak):
            # an unfinished number at the very end: keep the request open
            pass
        i = end if end > i else i + 1

    mentions.sort(key=lambda m: m.start)
    for m in mentions:
        m.w0, m.w1 = toks[m.start].word, toks[m.end - 1].word

    # ---- 4. Negation ---------------------------------------------------------------------
    for m in mentions:
        if _ends_with_seq(toks, m.start, L.NEGATION_PREFIX, frozenset(L.FILLER_INNER)):
            # "not more than" is a price phrase, not a negation of what follows
            if not (m.slot == "max_price"):
                m.negated = True
    for idx, t in enumerate(toks):
        if t.text not in L.NEGATION_SUFFIX:
            continue
        # Hindi postfix negation: "M size nahi, small" / "kaala nahi, safed"
        before = [m for m in mentions if m.end <= idx and idx - m.end <= 2]
        after = [m for m in mentions if m.start > idx]
        if after:
            target_slot = after[0].slot
            prior = [m for m in mentions if m.end <= idx and m.slot == target_slot]
            if prior:
                prior[-1].negated = True
        elif before:
            before[-1].negated = True

    # ---- 5. Slot values: last positive mention wins --------------------------------------
    slots = {s: None for s in SLOTS}
    exclusions = {s: set() for s in SLOTS}
    history = {s: [] for s in SLOTS}
    for m in mentions:
        if m.negated:
            if not isinstance(m.value, frozenset):
                exclusions[m.slot].add(m.value)
            continue
        cur = slots[m.slot]
        if m.slot == "category" and isinstance(m.value, frozenset) and isinstance(cur, str) and cur in m.value:
            continue   # "running shoes ... shoes": keep the specific reading
        if cur is not None and cur != m.value:
            history[m.slot].append(cur)
        slots[m.slot] = m.value
        exclusions[m.slot].discard(m.value)

    # sizes only exist for some categories
    cat = slots["category"]
    if slots["size"] is not None and cat is not None:
        cats = cat if isinstance(cat, frozenset) else {cat}
        valid = set().union(*(vocab.sizes_by_category.get(c, set()) for c in cats))
        if not valid:
            slots["size"] = None

    # ---- 6. Roles per word (for traces and the console) ------------------------------------
    for m in mentions:
        role = "negated" if m.negated else m.slot
        for p in range(m.start, m.end):
            roles[toks[p].word] = role
    for p, t in enumerate(toks):
        if t.word in roles:
            continue
        if cue_role[p]:
            roles[t.word] = cue_role[p]
        elif _is_price_cue_at(toks, p):
            roles[t.word] = "max_price"
        elif t.text in L.SIZE_PREFIX_CUES or t.text in L.SIZE_SUFFIX_CUES:
            roles[t.word] = "size"
        elif t.text in L.CURRENCY_WORDS:
            roles[t.word] = "max_price"

    # ---- 7. Open / tail state at the last word ------------------------------------------
    open_, reason = _open_state(toks, consumed, cue_role, mentions, vocab)
    tail = _is_tail(toks, consumed, cue_role)
    for p, t in enumerate(toks):
        if t.word not in roles:
            roles[t.word] = "tail" if (t.text in L.TAIL_WORDS and t.text not in L.NON_TAIL_OPENERS) else "other"
    unknown = [t.text for p, t in enumerate(toks) if not consumed[p] and roles.get(t.word) == "other"
               and t.text not in L.NON_TAIL_OPENERS]

    return Reading(slots=slots, exclusions={k: v for k, v in exclusions.items() if v},
                   mentions=mentions, roles=roles, events=events, open=open_, open_reason=reason,
                   tail=tail, last_word=len(words), unknown_words=unknown,
                   last_text=toks[-1].text if toks else "")


def _can_follow(prev, nxt):
    """May number token `nxt` continue the same spoken number as `prev`?"""
    pk, pv = prev
    nk, nv = nxt
    if nk in ("hundred", "thousand", "lakh"):
        return pk in ("digit", "unit", "fwhole", "fprefix") or (pk == "hundred" and nk != "hundred")
    if pk in ("hundred", "thousand", "lakh"):
        if nk in ("unit", "fprefix", "fwhole"):
            return True
        return pk == "thousand" and nk == "digit" and 100 <= nv < 1000     # "2 thousand 500"
    if pk == "unit" and nk == "unit":
        return pv >= 20 and pv % 10 == 0 and nv < 10                      # "twenty five"
    if pk == "fprefix" and nk in ("unit", "digit"):
        return True                                                         # "saadhe teen"
    return False


def _run_value(run):
    total, cur, frac = 0.0, 0.0, 0.0
    for _, (kind, v) in run:
        if kind == "digit":
            cur += v
        elif kind == "kilo":
            total += v
            cur = 0.0
        elif kind == "unit":
            cur += v
        elif kind == "fwhole":
            cur += v
        elif kind == "fprefix":
            frac += v
        elif kind == "hundred":
            cur = ((cur or 1) + frac) * 100
            frac = 0.0
        elif kind == "thousand":
            total += ((cur or 1) + frac) * 1000
            cur, frac = 0.0, 0.0
        elif kind == "lakh":
            total += ((cur or 1) + frac) * 100000
            cur, frac = 0.0, 0.0
    return total + cur


def _is_price_cue_at(toks, p):
    for seq in L.PRICE_PREFIX_CUES + L.PRICE_SUFFIX_CUES:
        for off in range(len(seq)):
            s = p - off
            if s >= 0 and s + len(seq) <= len(toks) and tuple(t.text for t in toks[s:s + len(seq)]) == seq:
                return True
    return False


def _classify_number(toks, start, end, value, strong, vocab, currency):
    n = len(toks)
    prev = toks[start - 1].text if start > 0 else ""
    prev_brk = toks[start - 1].brk if start > 0 else ""
    nxt = toks[end].text if end < n else ""
    last_brk = toks[end - 1].brk
    price_prefix = _ends_with_seq(toks, start, L.PRICE_PREFIX_CUES, frozenset(L.PRICE_GAP_WORDS))
    price_suffix = (not last_brk) and end < n and _match_seq(toks, end, L.PRICE_SUFFIX_CUES) > 0
    currency = currency or (start > 0 and prev in L.CURRENCY_WORDS and not prev_brk) or \
        (not last_brk and nxt in L.CURRENCY_WORDS)
    size_prefix = prev in L.SIZE_PREFIX_CUES and not prev_brk
    size_suffix = (not last_brk) and nxt in L.SIZE_SUFFIX_CUES

    def as_size():
        if value == int(value) and str(int(value)) in vocab.numeric_sizes:
            return ("size", str(int(value)))
        return None

    def as_price():
        if 100 <= value <= 10_000_000:
            return ("max_price", int(round(value)))
        return None

    if size_prefix and not currency and value < 100:
        return as_size()
    if price_prefix or price_suffix or currency:
        return as_price()
    if size_suffix:
        return as_size()
    if not strong:
        return None
    if value >= 100:
        return as_price()
    return as_size()


_CUE_PREFIXES = {seq[:i] for seq in (L.CORRECTION_CUES + L.LATE_CONSTRAINT_CUES + L.PRICE_PREFIX_CUES
                                      + L.PRICE_SUFFIX_CUES) for i in range(1, len(seq))}


def _open_state(toks, consumed, cue_role, mentions, vocab):
    """Is something still being said at the last word?"""
    if not toks:
        return True, "nothing heard yet"
    n = len(toks)
    last = toks[-1]
    if last.brk == ".":
        pass
    # a correction cue with no value after it
    corr = [p for p in range(n) if cue_role[p] == "correction"]
    if corr:
        after = [m for m in mentions if m.start > corr[-1]]
        if not after:
            return True, "correction in progress"
    # the last words could be the start of a cue ("i" -> "i mean", "up" -> "up to")
    for ln in (3, 2, 1):
        if ln <= n and not any(t.brk for t in toks[n - ln:]):
            if tuple(t.text for t in toks[n - ln:]) in _CUE_PREFIXES:
                return True, "cue may continue"
    # an unfinished number
    if _number_token(last) and not last.brk:
        return True, "number still being spoken"
    # a cue that announces a value
    if not last.brk and (last.text in L.SIZE_PREFIX_CUES or _ends_with_seq(toks, n, L.PRICE_PREFIX_CUES)
                         or last.text in L.CURRENCY_WORDS):
        return True, "value announced"
    if not last.brk and last.text in {"in", "from", "by", "only", "of", "and", "or", "aur", "ya", "not",
                                      "except", "colour", "color", "brand", "make", "change"}:
        return True, "phrase continues"
    # a pending Hindi postfix negation / late cue with nothing after it
    if cue_role[-1] == "late":
        return True, "late constraint announced"
    # the last token could still grow into a longer phrase with a different meaning
    for ln in range(1, min(vocab.max_len, n)):
        key = tuple(t.text for t in toks[n - ln:])
        if any(t.brk for t in toks[n - ln:]):
            break
        vals = vocab.prefixes.get(key)
        if vals:
            here = vocab.phrases.get(key)
            if here is None or any(v != here for v in vals):
                return True, "phrase may continue"
    return False, ""


def _is_tail(toks, consumed, cue_role):
    if not toks:
        return False
    p = len(toks) - 1
    t = toks[p]
    if consumed[p] or cue_role[p]:
        return False
    if t.text in L.NON_TAIL_OPENERS and not (t.text in L.WEAK_TAIL_WORDS):
        return False
    if t.text in L.TAIL_WORDS:
        return True
    if t.text in L.WEAK_TAIL_WORDS and p > 0 and toks[p - 1].text in L.WEAK_TAIL_AFTER:
        return True
    return False


def _edit1(a, b):
    """True if a and b differ by exactly one edit (insert, delete, substitute, transpose)."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        if len(diff) == 1:
            return True
        return len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]]
    if len(a) > len(b):
        a, b = b, a
    for i in range(len(b)):
        if b[:i] + b[i + 1:] == a:
            return True
    return False
