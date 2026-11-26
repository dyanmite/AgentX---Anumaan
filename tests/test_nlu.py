"""Parser tests: jury-style tricky requests.  Run:  python tests/test_nlu.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "anumaan"))
import agent  # noqa: E402
import nlu    # noqa: E402

VOCAB, _ = agent._shared()

# (request, expected final slots: only the keys listed are checked; None = must be empty)
CASES = [
    # corrections
    ("black — no wait, white Pacevo sneakers", {"colour": "white", "brand": "Pacevo", "category": "sneakers"}),
    ("show me XS olive green shirt. no, change that to extra large", {"size": "XL", "colour": "olive", "category": "shirts"}),
    ("Pacevo yellow make that navy blue tshirt XL budget 0.7k", {"colour": "navy", "max_price": 700, "size": "XL"}),
    ("size 8, I mean size 7 Kudova slides", {"size": "7", "category": "sandals"}),
    ("Northweft, or rather Tanaro black pair of jeans 32 waist", {"brand": "Tanaro", "size": "32", "category": "jeans"}),
    ("olive size eight actually six slides", {"size": "6"}),
    ("black trackpants Zentrail ka M size nahi, small, 1700 se kam", {"size": "S", "max_price": 1700, "category": "track pants"}),
    ("Strydo hoodie in navy, nahi, in olive green, size M", {"colour": "olive", "size": "M"}),
    ("Horavo, matlab Tikkra wrist watch in bhura paanch hazaar tak", {"brand": "Tikkra", "colour": "brown", "max_price": 5000}),
    ("navy cap, scratch that, maroon cap", {"colour": "maroon", "category": "caps"}),
    # negation
    ("running shoes not black, white please", {"colour": "white"}),
    ("kaala nahi chahiye, safed joote", {"colour": "white"}),
    ("a cap but not navy", {"colour": None, "category": "caps"}),
    # numbers
    ("under two thousand five hundred", {"max_price": 2500}),
    ("within forty five hundred", {"max_price": 4500}),
    ("below one thousand five hundred", {"max_price": 1500}),
    ("saadhe teen hazaar tak", {"max_price": 3500}),
    ("pandrah sau se kam", {"max_price": 1500}),
    ("dedh hazaar ke andar", {"max_price": 1500}),
    ("budget Rs. 4000 size 9", {"max_price": 4000, "size": "9"}),
    ("up to ₹1,500, XS", {"max_price": 1500, "size": "XS"}),
    ("less than 0.8k for the gym", {"max_price": 800}),
    ("less than 6,000 7 UK", {"max_price": 6000, "size": "7"}),
    ("size nine 3500 tak", {"size": "9", "max_price": 3500}),
    ("ek chhe number blue jogging shoes", {"size": "6", "category": "running shoes"}),
    ("das number sneakers", {"size": "10"}),
    ("one more thing, size L", {"size": "L"}),
    ("do you have Pacevo caps", {"max_price": None, "size": None, "brand": "Pacevo"}),
    ("not more than seven hundred", {"max_price": 700}),
    ("waist 28 denims", {"size": "28", "category": "jeans"}),
    ("double XL kurta", {"size": "XXL", "category": "kurtas"}),
    ("2XL olive jacket", {"size": "XXL"}),
    # synonyms / categories
    ("hooded sweatshirt", {"category": "hoodies"}),
    ("running sneakers", {"category": "running shoes"}),
    ("casual sneakers", {"category": "sneakers"}),
    ("bag pack", {"category": "backpacks"}),
    ("floaters", {"category": "sandals"}),
    ("headset", {"category": "headphones"}),
    ("navy like tee", {"colour": "navy", "category": "t-shirts"}),
    ("gray Zentrail trackpants", {"colour": "grey", "category": "track pants"}),
    ("golden watch", {"colour": "gold", "category": "watches"}),
    ("laal t shirt", {"colour": "red", "category": "t-shirts"}),
    ("Kesar Loom kurta", {"brand": "Kesar Loom"}),
    ("small backpack", {"size": None, "category": "backpacks"}),
    ("Urbanyxx jacket", {"brand": "Urbanyx"}),
]

OPEN_CASES = [  # the request is still mid-value: never commit here
    "Pacevo black running shoes under two",
    "Pacevo black running shoes size",
    "Pacevo black running shoes, no",
    "Pacevo black running shoes I",
    "Pacevo black running shoes up",
    "Pacevo black running shoes in",
    "Pacevo black running shoes oh",
    "Pacevo black kurta M size nahi",
]
TAIL_CASES = [("Pacevo black sneakers size 9 please", True), ("Pacevo black sneakers size 9 for my", True),
              ("Pacevo black sneakers size 9 for", False), ("Pacevo black sneakers size 9", False)]


def main():
    bad = 0
    for text, want in CASES:
        r = nlu.parse(text.split(), VOCAB)
        for k, v in want.items():
            got = r.slots.get(k)
            if got != v:
                bad += 1
                print(f"FAIL  {text!r}: {k} = {got!r}, expected {v!r}")
    for text in OPEN_CASES:
        r = nlu.parse(text.split(), VOCAB)
        if not r.open and "nahi" not in text:
            bad += 1
            print(f"FAIL  should be open: {text!r}")
        if "nahi" in text and r.slots.get("size") is not None:
            bad += 1
            print(f"FAIL  negated size still set: {text!r}")
    for text, want in TAIL_CASES:
        r = nlu.parse(text.split(), VOCAB)
        if r.tail != want:
            bad += 1
            print(f"FAIL  tail({text!r}) = {r.tail}, expected {want}")
    total = sum(len(w) for _, w in CASES) + len(OPEN_CASES) + len(TAIL_CASES)
    print(f"{total - bad}/{total} checks passed")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
