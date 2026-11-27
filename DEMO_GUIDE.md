# Anumaan demo guide (plain English)

Read this once and you can demo it. No coding knowledge needed.

---

## 1. What is this, in one breath?

A shopper says something like:

> "get me a Northweft navy t-shirt under 2500, large… I mean extra large, for the gym"

Most shopping apps wait for the shopper to **finish**, then search.

**Anumaan doesn't wait.** It reads the sentence **one word at a time**, like a good shop assistant who starts walking to the shelf halfway through your sentence. As soon as it is **sure** which product you want, it shows it. That is often a few words *before* you finish talking.

The hard part, and our big idea: it must **never show the wrong product**. People change their minds mid-sentence ("large… I mean extra large"). So Anumaan has to know *when* it is safe to commit.

**Our result:** it finds the right product early, it was right 100% of the time on the test set, and it showed a wrong product **zero** times.

> "Anumaan" (अनुमान) means "informed guess" in Hindi.

---

## 2. The idea, as an analogy

Imagine you're a shopkeeper and a customer says, word by word:

| Customer says… | A smart shopkeeper thinks… |
|---|---|
| "Northweft…" | A brand. Lots of products. Keep listening. |
| "…navy t-shirt…" | Narrowing down. Still a few options. |
| "…under 2500, large…" | Probably this one… but they *just* said a size. They might correct it. **Wait.** |
| "…I mean extra large…" | Good thing I waited! Changed to XL. |
| "…for…" | They've **moved on** to *why* they want it. The details are done. **Grab it now.** |
| "…the gym." | (Already holding the right shirt.) |

That's exactly what Anumaan does. The key insight we **measured**:
- If you commit **right after a value** (like "large"), you're wrong **9.4%** of the time, because people correct themselves right after saying a value.
- If you commit **after a "moving on" word** ("for", "please", "chahiye"), you were wrong **0 out of 182** times.

So Anumaan waits for that "moving on" moment. That's the whole trick.

---

## 2b. What can you ask for? (read this before demoing!)

Anumaan searches the **challenge's practice store**, not Amazon. It has **1,074 products, all fashion and lifestyle**, from **made-up brands**.

- **Products:** backpacks, caps, dresses, headphones, hoodies, jackets, jeans, kurtas, running shoes, sandals, shirts, sneakers, t-shirts, track pants, wallets, watches
- **Brands:** Audora, Carrafel, Horavo, Kesar Loom, Kudova, Ledgerly, Loomsy, Mehrin, Northweft, Pacevo, Packwise, Sonquil, Strydo, Tanaro, Tikkra, Urbanyx, Wavlo, Zentrail
- **Colours, sizes, budget:** any common colour; sizes like S/M/L/XL or shoe sizes 6–11; a budget like "under 2500", "below 1.5k", "satrah sau ke andar".

**There are no laptops, phones, or real brands (Asus, Nike, Samsung…).** If you ask for "Asus gaming laptop", it correctly finds nothing and never commits. The screen then says "Nothing in this store matches 'asus', 'gaming', 'laptop'" and shows the closest keyword match (a *laptop backpack*), clearly marked as not an answer. There's also a **"What can I ask for?"** link under the example buttons that lists all of this.

Good requests to type live (each one commits early, which I've tested):
- "I want white Strydo running shoes size 9, no wait, 10, under 6000 for my dad please" (correction; commits 3 words early)
- "Loomsy pink dress size S under 3000 for a party please" (commits 3 words early)
- "mujhe maroon Tanaro kurta size L do hazaar ke andar chahiye shaadi ke liye" (Hinglish; commits 3 words early)

**Why some requests don't commit early:** if 2 or more products still fit everything you said (say, two black Pacevo hoodies in M under 3000), Anumaan **waits** instead of guessing. At the end it picks the best match. That's the "never show a wrong product" rule working. Add one more detail (brand, colour, size or budget) and end with a "moving on" phrase ("for my dad", "please", "chahiye") to see the early commit.

> **If a judge asks "Can it do laptops?":** "Yes, if the store sells them. A shop only has to load its own catalogue. The challenge gave us this fashion catalogue, so that's what it searches."

---

## 3. The four steps (what the strip on top of the screen shows)

1. **Listen:** it hears the next word.
2. **Understand:** it fills 5 boxes: **category, colour, size, budget, brand**.
3. **Commit:** when exactly one product fits **and** the shopper has moved on, it locks in the answer (shown in **gold**).
4. **Result:** the product is shown, and checked again at the end of the sentence.

---

## 4. How to start it

In the project folder, run:

```
python console/server.py
```

Then open **http://127.0.0.1:8765** in Chrome. Use light mode for presenting (the moon/sun button, top right).

---

## 5. The three screens: what to point at

### Listen (the main demo)
- **Pick an example** (it plays straight away) **or type your own and press Play**. The sentence is fed to Anumaan word by word, so you can watch it think. There's **no sound**: the button plays the words *into* the agent, not out loud.
- **Coloured words** = words it understood. Green underline = category, purple = colour, blue = size, olive = budget, brown = brand.
- **Struck-through red word** = something the shopper corrected ("large" → "extra large").
- **Gold ring + "Committed" tag** = the exact word where it locked in the answer.
- **Result card** (middle) = the product it chose. It turns gold when committed.
- **Decision** (right) = four checklist items. When all four are ticked, it commits. The **confidence bar** has to cross the black line (0.975).
- **Word by word** (bottom) = bar chart. Taller bar = fewer products left. The gold bar marks the commit. The **black line is confidence**: it rises word by word, and the commit happens the moment it crosses the dashed line (0.975).
- **Extra searches** (next to Speak) = the adjustable limit on wasted searches. "No limit" is the default. Anumaan almost never needs a second search anyway.
- **Speak** button = say your request out loud instead (needs Chrome and a mic).

### Replay
- Every one of the 300 official test requests, replayable word by word.
- Use the **◀ ▶ buttons** to step through one word at a time. That's great for explaining.
- The amber badge "**3 words early**" means it found the right product 3 words before the shopper finished.

### Ledger (the proof)
- **43.9** = our score from the competition's official scoring script. **Baseline (the organisers' simple version) = 20.0.** That's +119%.
- **Accuracy 100%**, **Wrong commits 0**.
- **Risk dial** = we tested three settings: Cautious, Anumaan, Bold. Bold scores slightly more (44.4) but **shows wrong products 3 times**. We chose **zero mistakes**.
- "Unseen wording I / II" = 1,200 extra requests we generated with words the system had never seen. **Still zero wrong commits.**
- **Search limit** (bottom) = the same agent scored with 0, 1, 2 or unlimited extra searches. On the dev set they're all identical, because it uses exactly 1 search. On Unseen wording I, a cap of 0 removes every wasted search but loses a few big corrections, so the score drops slightly (43.2 → 43.0). Click a row to apply that limit everywhere.

---

## 6. A 3-minute live demo you can follow

For the recorded video, follow **[VIDEO_SCRIPT.md](VIDEO_SCRIPT.md)** (take 2). It has exact timings and lines. For a live demo in front of judges, this shorter version works:

| Do this | Say this |
|---|---|
| Open **Listen** (zoom the page to 80%). Click **Plain**. | "Shopping apps wait for you to finish. Anumaan finds the product *while* you're still talking, and never shows the wrong one." |
| Point at the black **confidence line** in *Word by word*. | "Confidence after every word. When it crosses the dashed line at 0.975, it commits. Here, three words early." |
| Click **Correction**. Point at the struck-through "large". | "The shopper changed their mind. Confidence stayed low during the correction, so it wasn't fooled." |
| Click **Late detail**. | "It sounded finished at 'kurta', but no size yet, so it waited for the late detail." |
| Click **Hinglish**. | "'Nahi' as a correction, 'dikhao na' as the end." |
| Go to **Ledger**; click Unseen wording I and II; show **Search limit**. | "43.9 against a baseline of 20, zero wrong products, even on 1,200 unseen sentences. Wasted searches are capped, and the cap is adjustable." |
| Back to Listen; press **Speak**. | "Typed or spoken, under a millisecond per word, with no AI model to pay for." |

**Practice tip:** in **Replay**, the ◀ ▶ buttons let you pause on any word and explain it calmly.

---

## 7. Questions judges might ask (simple answers)

**"Is this using ChatGPT or some AI model?"**
No. It's a fast rule-based language reader we built, plus the catalogue. No model sits on the scored path. So it's instant (under 1 ms per word), free to run, and gives the same answer every time.

**"How does it know when to commit?"**
It multiplies two chances: *only one product fits* × *no correction is still coming*. It commits when that reaches 0.975. The second number comes from measuring 300 real requests: corrections come right after values, never after "moving on" words.

**"What if the shopper changes their mind after it commits?"**
It double-checks at the end of the sentence and fixes the answer. On all our test sets this never happened (0 wrong commits).

**"Why not commit even earlier?"**
We tested it (the "Bold" setting). It's a little earlier but shows the wrong product sometimes. Showing a wrong product is worse for shoppers, especially elderly or first-time online shoppers.

**"Does it work on new sentences it hasn't seen?"**
Yes. We generated 1,200 new requests with unfamiliar wording. It scored 43.2 and 43.6, with zero wrong commits. Where it misses, it's because of words it doesn't know, and then it waits instead of guessing wrong.

**"Does it work for Hindi / Hinglish?"**
Yes: Hindi numbers ("satrah sau", "paanch hazaar"), corrections ("nahi", "matlab"), and endings ("chahiye", "dikhao na").

**"How many searches does it use?"**
Exactly 1 per request. Searching costs points, so it waits until one search is enough.

**"Would it scale to a real store with millions of products?"**
Yes. Its speed depends on the sentence length, not the catalogue size. A new shop only needs its product list loaded.

---

## 8. Mini glossary

- **Commit:** the moment it decides "this is the product" and shows it.
- **Wrong commit:** it showed a product, then had to change it. The worst outcome, heavily penalised.
- **Earliness:** how many words *before the end* it found the right product.
- **Baseline:** the simple version the organisers gave us, which waits for the full sentence.
- **Confidence:** how sure it is. It commits at 0.975.
- **Dev set:** the 300 practice requests the organisers gave us.
- **Filters / slots:** the 5 things it listens for: category, colour, size, budget, brand.
