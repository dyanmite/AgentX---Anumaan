"""Vocabulary for the Anumaan parser.

Everything here is either derived from catalogue.csv at start-up (allowed by the rules:
"read catalogue.csv as much as you like to build vocabularies") or hand-written synonym
knowledge. No product ids are stored here and no product lookups happen at run time.
"""
from __future__ import annotations

# --------------------------------------------------------------------------------------
# Categories. Canonical names are the catalogue's category values.
# A phrase may map to a *set* of categories when it is genuinely ambiguous ("shoes").
# --------------------------------------------------------------------------------------
CATEGORY_PHRASES = {
    "track pants": [
        "track pants", "track pant", "trackpants", "trackpant", "track-pants", "joggers", "jogger",
        "jogging pants", "jogging pant", "sweatpants", "sweat pants", "trackies", "lowers",
        "track lower", "track lowers", "jogging bottoms",
    ],
    "jackets": [
        "jacket", "jackets", "windcheater", "windcheaters", "windbreaker", "windbreakers",
        "bomber", "bomber jacket", "puffer", "puffer jacket", "denim jacket", "jaket",
    ],
    "shirts": [
        "shirt", "shirts", "casual shirt", "casual shirts", "formal shirt", "formal shirts",
        "button down", "button-down", "button down shirt",
    ],
    "dresses": ["dress", "dresses", "frock", "frocks", "one piece", "one-piece", "maxi dress", "midi dress"],
    "kurtas": ["kurta", "kurtas", "kurti", "kurtis", "kurta set"],
    "hoodies": [
        "hoodie", "hoodies", "hoody", "hooded sweatshirt", "hooded sweatshirts", "sweatshirt",
        "sweatshirts", "hooded jacket", "hooded top",
    ],
    "running shoes": [
        "running shoes", "running shoe", "jogging shoes", "jogging shoe", "running sneakers",
        "running sneaker", "runners", "running trainers", "jogging sneakers", "run shoes",
        "running joote", "running jute",
    ],
    "sneakers": [
        "sneakers", "sneaker", "casual sneakers", "casual sneaker", "casual shoes", "casual shoe",
        "lifestyle sneakers", "lifestyle shoes", "kicks", "street shoes",
    ],
    "t-shirts": [
        "t-shirt", "t-shirts", "tshirt", "tshirts", "t shirt", "t shirts", "tee", "tees",
        "tee shirt", "tee shirts", "t-shirt", "teeshirt", "round neck tee",
    ],
    "sandals": [
        "sandals", "sandal", "slides", "slide", "sliders", "floaters", "floater", "flip flops",
        "flip-flops", "flipflops", "flip flop", "slippers", "slipper", "chappal", "chappals",
        "chappals", "flats sandals",
    ],
    "jeans": ["jeans", "jean", "denims", "denim", "pair of jeans", "denim jeans", "denim pants"],
    "backpacks": [
        "backpack", "backpacks", "back pack", "back packs", "bag pack", "bagpack", "bag packs",
        "rucksack", "rucksacks", "school bag", "college bag", "laptop bag", "laptop backpack",
        "bag", "bags", "daypack",
    ],
    "caps": ["cap", "caps", "baseball cap", "baseball caps", "hat", "hats", "topi", "snapback"],
    "headphones": [
        "headphones", "headphone", "headset", "headsets", "earphones", "earphone", "earbuds",
        "ear buds", "over ear headphones", "over-ear headphones", "wireless headphones",
    ],
    "watches": ["watch", "watches", "wrist watch", "wrist watches", "wristwatch", "wristwatches", "ghadi", "ghadiyan"],
    "wallets": ["wallet", "wallets", "purse", "batua", "card holder", "billfold"],
}

# Phrases that name a family but not one category: resolved by the catalogue, never guessed.
AMBIGUOUS_CATEGORY_PHRASES = {
    ("running shoes", "sneakers"): [
        "shoes", "shoe", "joote", "joota", "jute", "juta", "trainers", "trainer", "sports shoes",
        "sport shoes", "sports shoe", "footwear",
    ],
}

# --------------------------------------------------------------------------------------
# Colours. Canonical names are the catalogue's colour values.
# --------------------------------------------------------------------------------------
COLOUR_PHRASES = {
    "black": ["black", "jet black", "pitch black", "kaala", "kala", "kaali", "kali", "kaale", "kale", "kaalaa"],
    "navy": ["navy", "navy blue", "dark blue", "midnight blue", "deep blue", "navy-blue"],
    "grey": ["grey", "gray", "charcoal", "charcoal grey", "charcoal gray", "ash grey", "ash gray",
             "dark grey", "dark gray", "light grey", "light gray", "slate grey", "slate gray", "greyish", "grayish"],
    "blue": ["blue", "light blue", "sky blue", "royal blue", "baby blue", "neela", "neeli", "neele",
             "nila", "nili", "nile", "aasmani", "asmani"],
    "white": ["white", "off white", "off-white", "ivory", "safed", "safaid", "sufaid", "safet", "milky white"],
    "olive": ["olive", "olive green", "army green", "military green", "olive-green"],
    "red": ["red", "laal", "lal", "crimson", "scarlet", "bright red", "cherry red"],
    "maroon": ["maroon", "burgundy", "wine", "wine red", "mehroon", "maroon red", "oxblood"],
    "green": ["green", "hara", "hari", "hare", "bottle green", "emerald", "emerald green", "forest green", "dark green"],
    "beige": ["beige", "sand", "nude", "oatmeal", "biscuit"],
    "brown": ["brown", "bhura", "bhuri", "bhure", "chocolate", "chocolate brown", "coffee", "coffee brown", "dark brown"],
    "yellow": ["yellow", "peela", "peeli", "peele", "pila", "pili", "mustard", "mustard yellow", "lemon yellow"],
    "pink": ["pink", "gulabi", "baby pink", "light pink", "hot pink", "rani pink"],
    "tan": ["tan", "camel", "tan brown", "cognac"],
    "gold": ["gold", "golden", "rose gold", "sunehra", "sunehri", "sunehre"],
    "silver": ["silver", "chandi", "silvery"],
}

# --------------------------------------------------------------------------------------
# Sizes (letter sizes). Numeric sizes are handled by the number parser + size cues.
# --------------------------------------------------------------------------------------
SIZE_PHRASES = {
    "XS": ["xs", "extra small", "x small", "x-small", "xsmall", "extra-small"],
    "S": ["s", "small", "sm"],
    "M": ["m", "medium", "med"],
    "L": ["l", "large", "lg"],
    "XL": ["xl", "extra large", "x large", "x-large", "xlarge", "extra-large"],
    "XXL": ["xxl", "2xl", "double xl", "double extra large", "extra extra large", "xx large",
            "xx-large", "xxlarge", "2 xl", "double x l"],
}

# --------------------------------------------------------------------------------------
# Numbers
# --------------------------------------------------------------------------------------
EN_UNITS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fourty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
HI_UNITS = {
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "paach": 5,
    "chhe": 6, "chhah": 6, "che": 6, "chah": 6, "saat": 7, "aath": 8, "aat": 8, "nau": 9,
    "das": 10, "dus": 10, "gyarah": 11, "gyaarah": 11, "barah": 12, "baarah": 12, "terah": 13,
    "chaudah": 14, "pandrah": 15, "pandra": 15, "solah": 16, "satrah": 17, "satra": 17,
    "atharah": 18, "athara": 18, "unnis": 19, "bees": 20, "pachees": 25, "pachchees": 25,
    "pachis": 25, "chalis": 40, "chaalis": 40, "pachaas": 50, "pachas": 50,
}
# Words that are also ordinary words; only numbers when a multiplier or size cue follows.
WEAK_NUMBER_WORDS = {"one", "a", "ek", "do", "che", "aat", "das", "bees", "char", "teen", "nau"}
HUNDRED_WORDS = {"hundred", "sau"}
THOUSAND_WORDS = {"thousand", "k", "hazaar", "hazar", "hajar", "hazzar"}
LAKH_WORDS = {"lakh", "lac", "lakhs"}
FRACTION_PREFIX = {"saadhe": 0.5, "sadhe": 0.5, "saade": 0.5, "sava": 0.25, "sawa": 0.25, "paune": -0.25}
FRACTION_WHOLE = {"dedh": 1.5, "dhai": 2.5, "dhaai": 2.5, "adhai": 2.5}

CURRENCY_WORDS = {"rs", "rs.", "₹", "inr", "rupees", "rupee", "rupaye", "rupay", "rupiya", "bucks"}

# Price cues before a number ("under 2000"), longest first when matched.
PRICE_PREFIX_CUES = [
    ("not", "more", "than"), ("no", "more", "than"), ("not", "over"), ("not", "above"),
    ("not", "exceeding"), ("less", "than"), ("lesser", "than"), ("cheaper", "than"),
    ("up", "to"), ("upto",), ("under",), ("below",), ("within",), ("max",), ("maximum",),
    ("budget",), ("at", "most"), ("at", "max"), ("beneath",), ("till",), ("tops",),
    ("price", "limit"), ("max", "price"), ("budget", "of"),
]
# Price cues after a number ("2000 se kam", "1700 ke andar", "5000 tak").
PRICE_SUFFIX_CUES = [
    ("se", "kam"), ("se", "kum"), ("se", "neeche"), ("se", "niche"), ("ke", "andar"), ("ke", "neeche"), ("ke", "niche"), ("ke", "under"), ("tak",), ("max",),
    ("or", "less"), ("or", "below"), ("or", "under"), ("and", "below"), ("and", "under"),
    ("ka", "budget"), ("budget",),
]
# Tokens that may sit between a price cue and its number.
PRICE_GAP_WORDS = {"rs", "rs.", "₹", "inr", "of", "is", "just", "only", "around", "about", "the", "a", "my"}

SIZE_PREFIX_CUES = {"size", "uk", "us", "eu", "ind", "waist", "number", "sz"}
SIZE_SUFFIX_CUES = {"uk", "us", "eu", "waist", "number", "size", "nos"}

# --------------------------------------------------------------------------------------
# Discourse cues
# --------------------------------------------------------------------------------------
CORRECTION_CUES = [
    ("make", "that"), ("make", "it"), ("change", "that", "to"), ("change", "it", "to"),
    ("change", "that"), ("change", "it"), ("i", "mean"), ("i", "meant"), ("sorry",), ("oops",),
    ("no", "no"), ("no",), ("wait",), ("actually",), ("or", "rather"), ("rather",),
    ("nahi",), ("nahin",), ("nai",), ("matlab",), ("instead",), ("scratch", "that"),
    ("not", "that"), ("correction",), ("let", "me", "correct"), ("i", "said"),
    ("galti",), ("hold", "on"), ("on", "second", "thought"),
]
LATE_CONSTRAINT_CUES = [
    ("one", "more", "thing"), ("oh", "and"), ("and", "make", "sure"), ("make", "sure"),
    ("it", "has", "to", "be"), ("has", "to", "be"), ("should", "be"), ("must", "be"),
    ("aur", "haan"), ("aur", "han"), ("also",), ("plus",), ("btw",), ("by", "the", "way"),
]
NEGATION_PREFIX = [("not",), ("except",), ("anything", "but"), ("other", "than"), ("without",),
                   ("excluding",), ("but", "not")]
NEGATION_SUFFIX = {"nahi", "nahin", "nai", "mat", "nako"}

# Words that end the content part of a request: once one of them arrives after the
# filters are settled, the shopper has (almost always) finished specifying.
TAIL_WORDS = {
    "please", "pls", "plz", "plss", "thanks", "thank", "thankyou", "thx", "ty", "if", "as",
    "need", "needed", "urgently", "urgent", "asap", "today", "tomorrow", "tonight", "week",
    "weekend", "gift", "gifting", "wedding", "office", "gym", "party", "festival", "diwali",
    "holi", "eid", "christmas", "college", "school", "trip", "travel", "vacation", "nothing",
    "flashy", "simple", "chahiye", "chaiye", "chahie", "milega", "milegi", "milenge", "hai",
    "kya", "dikhao", "dikha", "dikhana", "na", "naa", "bhai", "ji", "brother", "sister", "dad",
    "mom", "mum", "father", "mother", "wife", "husband", "friend", "son", "daughter", "boyfriend",
    "girlfriend", "birthday", "anniversary", "daily", "everyday", "casual-wear", "regular",
    "available", "stock", "deliver", "delivery", "fast", "quickly", "soon",
}
# Only tail words right after "for"/"as" ("for my dad", "for a wedding", "as a gift").
WEAK_TAIL_WORDS = {"my", "the", "a", "an", "someone", "him", "her", "me", "myself", "his", "our", "mom's", "dad's"}
WEAK_TAIL_AFTER = {"for", "as"}
# A tail word only counts once the shopper has stopped giving filters. These openers
# announce more content (a late constraint or a correction) and never end a request.
NON_TAIL_OPENERS = {
    "oh", "and", "also", "plus", "one", "more", "thing", "make", "sure", "it", "it's", "its",
    "has", "to", "be", "aur", "haan", "han", "btw", "actually", "sorry", "oops", "wait", "no",
    "i", "matlab", "nahi", "nahin", "rather", "or", "instead", "change", "scratch", "hmm", "um",
    "uh", "umm", "like", "in", "from", "by", "only", "of", "ka", "ki", "ke", "size", "with",
    "under", "below", "within", "budget", "max", "upto", "up", "less", "not", "price", "for",
    "colour", "color", "brand", "pair", "some", "any", "wala", "waala", "wali", "waali",
}
FILLER_INNER = {"hmm", "um", "umm", "uh", "uhh", "like", "er", "erm", "so", "okay", "ok", "well"}

# Words that never close a request even though they carry no filter: hesitations and the
# openers of corrections ("oh wait", "hmm no"). Used by the eager commit trigger.
HESITATION_WORDS = {
    "oh", "ah", "aah", "hmm", "hm", "um", "umm", "uh", "uhh", "er", "err", "erm", "wait", "no",
    "nope", "nah", "sorry", "oops", "actually", "rather", "instead", "hold", "scratch", "change",
    "make", "not", "galti", "arre", "arey", "are", "accha", "achha", "acha", "haan", "han",
    "matlab", "nahi", "nahin", "nai", "well", "so", "okay", "ok", "like", "i", "let", "me",
    "correction", "also", "and", "or", "aur", "ya", "plus", "one", "but", "except", "only",
}
