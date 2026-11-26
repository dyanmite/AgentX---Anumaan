# Anumaan: certified anticipatory commerce

**Impact.** India's next few hundred million shoppers will speak rather than type, mix Hindi and English, and change their minds mid-sentence: "kaale nahi, safed joote". A good shop assistant walks to the shelf halfway through the request but never hands over the wrong item. Anumaan does the same. It shows the product before the shopper finishes, and only when it is sure. Wrong products cost elderly and low-literacy users most.

**Innovation.** Most anticipatory systems guess with an uncalibrated confidence score. Anumaan's confidence is built from two things it can measure. The catalogue is a closed world and extra words only add constraints, so once exactly one product fits everything heard, only a correction can change the answer. So confidence = P(only fit) × P(no correction still coming), and we measured where corrections land:
- committing right after a value is wrong 9.4% of the time;
- committing after a phrase-opening cue is wrong about 5% of the time;
- committing after the shopper moves on to closing words was wrong 0 times in 182 commits.

Anumaan commits when confidence reaches 0.975: a **unique** match, heard after the shopper has **moved on**. A "risk dial" in our console shows the trade-off openly. A lower threshold scores slightly higher but makes wrong commits, and we chose zero.

Searches are budgeted too. A search returning fewer than *k* products is a complete list, and later words that only narrow it are applied locally. The result is exactly one search per request.

**Build summary.**
- A deterministic incremental parser re-reads the request on every word. It handles:
  - corrections ("make that", "I mean", "nahi", "matlab");
  - negations;
  - spoken and Hindi numbers ("one thousand five hundred", "saadhe teen hazaar", "0.8k");
  - synonyms and Hinglish;
  - unfinished values, which hold the commit.
- Stretch goals: Hinglish requests, a live voice demo (browser speech-to-text into the same loop), and a tunable cap on wasted searches.
- The Anumaan Console replays any request word by word: filters forming, corrections struck through, the shelf narrowing, confidence against its threshold, and the official score.
- Results with the official `evaluate.py`:

  | Set | Score | Accuracy | Wrong commits | Searches/request |
  |---|---|---|---|---|
  | dev | **43.9** (baseline 20.0) | 100% (baseline 52.7%) | 0 | 1.00 |
  | Unseen wording I (600 generated requests) | 43.2 | | 0 | |
  | Unseen wording II (600 generated requests) | 43.6 | | 0 | |

- 87 parser tests and the agent checks pass. Everything reproduces with `python run_all.py`.

**Cost and scale.**
- No language model sits on the scored path. Latency is about 0.5 ms per word on one CPU core.
- Zero inference cost per request: one catalogue search and pure Python. A million requests a day fit on a single small server.
- Cost scales with sentence length, not catalogue size; onboarding a retailer means loading their catalogue.
- The same per-word loop runs on a live transcript, ready for voice storefronts, WhatsApp shops and ONDC sellers.
