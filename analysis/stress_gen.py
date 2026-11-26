"""Generate a stress set with wording that is NOT in dev.jsonl, to test generalisation.

    python analysis/stress_gen.py            # writes analysis/stress.jsonl (seeded, reproducible)
    cd starter_kit/ps1-anticipatory-commerce
    python evaluate.py --agent ../../anumaan/agent.py --data ../../analysis/stress.jsonl

Requests are built from catalogue rows with the same shape as dev (filters -> one target,
corrections, late constraints, Hinglish), but with new openers, fillers, correction cues,
synonyms and number formats. ~10% use words outside our lexicon on purpose ("out_of_vocab")
to check the agent degrades safely (no wrong commits) rather than guessing.
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "starter_kit/ps1-anticipatory-commerce"))
from search import load_catalogue  # noqa: E402

R = random.Random(20261122)
CAT = load_catalogue()

OPENERS = ["", "", "hi,", "hello,", "please show me", "I want to buy", "searching for", "could you get me",
           "I am looking for", "need", "find me", "got any", "do you sell", "show", "I'd love",
           "mujhe chahiye", "bhaiya, dikhao", "kya aapke paas", "mere liye", "ek"]
FILLERS = ["", "", "", "please", "for my sister", "need it by friday", "it's urgent", "thanks a lot",
           "for a party", "jaldi chahiye", "if available", "for my mom", "for college", "for a trip",
           "thank you so much", "for daily use", "for my husband", "asap please", "for my son",
           "milega kya?", "chahiye bhai"]
CORR_CUES = ["no wait,", "sorry,", "I mean", "actually", "make that", "scratch that,", "hmm no,",
             "on second thought,", "nahi nahi,", "matlab", "oops,", "rather", "or rather", "change that to",
             "wait, I meant", "no no,"]
LATE_CUES = ["oh and", "one more thing,", "also", "btw", "and make sure it's", "plus", "aur haan,",
             "oh, and it has to be"]

COLOUR = {
    "black": ["black", "jet black", "kaala"], "navy": ["navy", "navy blue", "dark blue"],
    "grey": ["grey", "gray", "charcoal"], "blue": ["blue", "sky blue", "neela"],
    "white": ["white", "off white", "safed"], "olive": ["olive", "olive green", "army green"],
    "red": ["red", "laal", "crimson"], "maroon": ["maroon", "burgundy", "wine"],
    "green": ["green", "bottle green", "hara"], "beige": ["beige", "sand"],
    "brown": ["brown", "bhura", "chocolate brown"], "yellow": ["yellow", "mustard", "peela"],
    "pink": ["pink", "gulabi", "baby pink"], "tan": ["tan", "camel"], "gold": ["gold", "golden"],
    "silver": ["silver"],
}
CATEGORY = {
    "track pants": ["track pants", "joggers", "sweatpants", "trackpants"],
    "jackets": ["jacket", "windcheater", "bomber jacket"], "shirts": ["shirt", "casual shirt", "formal shirt"],
    "dresses": ["dress", "frock", "one piece"], "kurtas": ["kurta", "kurti"],
    "hoodies": ["hoodie", "hooded sweatshirt", "sweatshirt"],
    "running shoes": ["running shoes", "jogging shoes", "runners"],
    "sneakers": ["sneakers", "casual sneakers", "casual shoes"], "t-shirts": ["t-shirt", "tee", "tshirt"],
    "sandals": ["sandals", "slides", "flip flops", "chappals"], "jeans": ["jeans", "denims", "pair of jeans"],
    "backpacks": ["backpack", "rucksack", "laptop bag"], "caps": ["cap", "baseball cap", "hat"],
    "headphones": ["headphones", "headset", "earphones"], "watches": ["watch", "wrist watch", "wristwatch"],
    "wallets": ["wallet", "purse"],
}
# deliberately outside our lexicon: the agent should not guess these
OOV_COLOUR = {"navy": "ink blue", "grey": "smoke", "beige": "khaki-ish", "white": "chalk", "black": "onyx"}
OOV_CATEGORY = {"sneakers": "kicks-style shoes", "jackets": "shacket", "t-shirts": "crew neck", "track pants": "trackers"}
LETTER = {"XS": ["XS", "extra small", "size XS"], "S": ["S", "small", "size S", "S size"],
          "M": ["M", "medium", "size M", "M size"], "L": ["L", "large", "size L", "L size"],
          "XL": ["XL", "extra large", "size XL", "x-large"], "XXL": ["XXL", "double XL", "2XL", "extra extra large"]}
NUMW = {6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven"}
HIN = {6: "chhe", 7: "saat", 8: "aath", 9: "nau", 10: "das", 11: "gyarah"}
EN = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine",
      10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen",
      17: "seventeen", 18: "eighteen", 19: "nineteen", 20: "twenty", 25: "twenty five", 30: "thirty",
      35: "thirty five", 40: "forty", 45: "forty five", 50: "fifty", 55: "fifty five", 60: "sixty",
      65: "sixty five", 70: "seventy", 75: "seventy five", 80: "eighty", 85: "eighty five", 90: "ninety"}
HIN_HUNDREDS = {5: "paanch sau", 7: "saat sau", 8: "aath sau", 9: "nau sau", 12: "barah sau", 15: "pandrah sau",
                17: "satrah sau", 25: "pachees sau"}


def size_text(size, category):
    if size.isdigit():
        v = int(size)
        if category == "jeans":
            return R.choice([f"waist {v}", f"{v} waist", f"size {v}"])
        return R.choice([f"size {v}", f"UK {v}", f"{v} UK", f"size {NUMW.get(v, v)}", f"{HIN.get(v, v)} number",
                         f"US {v}" if False else f"size {v} UK"])
    return R.choice(LETTER[size])


def price_words(v):
    if v % 1000 == 0 and v <= 9000:
        return R.choice([f"{EN[v // 1000]} thousand", f"{v // 1000}k", f"{v:,}"])
    if v % 100 == 0 and (v // 100) in EN:
        return R.choice([f"{EN[v // 100]} hundred", f"{v:,}", f"{v / 1000:g}k", f"Rs {v}", f"₹{v:,}"])
    return f"{v:,}"


def price_text(v):
    w = price_words(v)
    hin = HIN_HUNDREDS.get(v // 100) if v % 100 == 0 else None
    options = [f"under {w}", f"below {w}", f"within {w}", f"up to {w}", f"max {w}", f"budget {w}",
               f"not more than {w}", f"less than {w}", f"no more than {w}", f"at most {w}", f"for under {w}",
               f"{v} se kam", f"{v} tak", f"{w} rupees max" if False else f"under Rs. {v}"]
    if hin:
        options += [f"{hin} se kam", f"{hin} ke andar", f"{hin} tak"]
    return R.choice(options)


def brand_text(b):
    return R.choice([b, f"by {b}", f"from {b}", f"only {b}", f"{b} brand", f"{b} ka"])


def nice_price(p):
    for step in (500, 1000, 100):
        v = ((p + step - 1) // step) * step
        if v >= p:
            return v
    return p


def match(f):
    out = []
    for p in CAT:
        if any(f.get(k) is not None and p[k] != f[k] for k in ("category", "colour", "size", "brand")):
            continue
        if f.get("max_price") is not None and p["price"] > f["max_price"]:
            continue
        out.append(p)
    return out


def pick_target():
    while True:
        p = R.choice(CAT)
        f = {"category": p["category"], "colour": p["colour"], "size": None, "brand": None, "max_price": None}
        order = ["size", "brand", "max_price"]
        R.shuffle(order)
        for k in order:
            if len(match(f)) == 1 and R.random() < 0.25:
                break
            if k == "size" and p["size"]:
                f["size"] = p["size"]
            elif k == "brand":
                f["brand"] = p["brand"]
            elif k == "max_price":
                f["max_price"] = nice_price(p["price"])
        if f["size"] is None and p["size"] and R.random() < 0.6:
            f["size"] = p["size"]
        m = match(f)
        if len(m) == 1 and m[0]["product_id"] == p["product_id"]:
            return p, f


def render(slot, v, f, oov=False):
    if slot == "category":
        return OOV_CATEGORY[v] if oov and v in OOV_CATEGORY else R.choice(CATEGORY[v])
    if slot == "colour":
        return OOV_COLOUR[v] if oov and v in OOV_COLOUR else R.choice(COLOUR[v])
    if slot == "size":
        return size_text(v, f["category"])
    if slot == "brand":
        return brand_text(v)
    return price_text(v)


def wrong_value(slot, v, f):
    if slot == "colour":
        return R.choice([c for c in COLOUR if c != v])
    if slot == "brand":
        return R.choice([b for b in {p["brand"] for p in CAT} if b != v])
    if slot == "size":
        pool = sorted({p["size"] for p in CAT if p["category"] == f["category"] and p["size"] and p["size"] != v})
        return R.choice(pool) if pool else None
    if slot == "category":
        return R.choice([c for c in CATEGORY if c != v])
    return None


def build(i):
    p, f = pick_target()
    kind = R.choices(["plain", "correction", "end_correction", "late", "code_mixed", "out_of_vocab"],
                     [40, 15, 10, 15, 10, 10])[0]
    slots = [s for s in ("colour", "brand", "category", "size", "max_price") if f[s] is not None]
    R.shuffle(slots)
    if "category" in slots and R.random() < 0.7:       # category tends to come early-mid
        slots.remove("category")
        slots.insert(min(len(slots), R.randint(0, 2)), "category")
    tags = []
    oov_slot = None
    if kind == "out_of_vocab":
        cands = [s for s in ("colour", "category") if (s == "colour" and f[s] in OOV_COLOUR) or
                 (s == "category" and f[s] in OOV_CATEGORY)]
        oov_slot = R.choice(cands) if cands else None
        tags.append("out_of_vocab")
    parts = [R.choice(OPENERS)]
    late = None
    if kind == "late" and len(slots) >= 3:
        late = slots.pop()
        tags.append("late_constraint")
    corr_slot = None
    if kind == "correction":
        corr_slot = R.choice([s for s in slots if s != "max_price"])
    for s in slots:
        if s == corr_slot:
            wv = wrong_value(s, f[s], f)
            if wv:
                parts.append(render(s, wv, f) + ("," if R.random() < 0.5 else ""))
                parts.append(R.choice(CORR_CUES))
                tags.append("correction")
        parts.append(render(s, f[s], f, oov=(s == oov_slot)) + ("," if R.random() < 0.2 else ""))
    if kind == "end_correction":
        s = R.choice([s for s in slots if s in ("colour", "size", "brand")] or [None])
        wv = wrong_value(s, f[s], f) if s else None
        if wv:
            # say the wrong value in the body, then correct it after the request sounded finished
            idx = next(j for j, t in enumerate(parts) if t and t.rstrip(",") == render(s, f[s], f).rstrip(",")) \
                if False else None
            body_parts = []
            for t in parts:
                body_parts.append(t)
            parts = [R.choice(OPENERS)] + [render(x, wv if x == s else f[x], f) for x in slots]
            parts[-1] += "."
            parts += [R.choice(["sorry, I meant", "no, change that to", "wait, I meant", "actually, make it",
                                "oops, I meant", "nahi, matlab"]), render(s, f[s], f)]
            tags.append("correction")
    if late:
        parts[-1] = parts[-1].rstrip(",") + R.choice([",", ".", ""])
        parts += [R.choice(LATE_CUES), render(late, f[late], f)]
    if kind == "code_mixed":
        tags.append("code_mixed")
    parts.append(R.choice(FILLERS))
    text = " ".join(t for t in parts if t).replace("  ", " ").strip()
    words = text.split()
    return {"id": f"stress-{i:04d}", "text": text, "words": words, "filters": f, "target": p["product_id"],
            "tags": sorted(set(tags))}


def main():
    out = ROOT / "analysis" / "stress.jsonl"
    with open(out, "w", encoding="utf-8") as fh:
        for i in range(600):
            fh.write(json.dumps(build(i), ensure_ascii=False) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
