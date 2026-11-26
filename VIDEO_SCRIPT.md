# 3-minute demo video: script and shot list

**Setup**
- Run `python console/server.py` and open http://127.0.0.1:8765 in a full-screen browser at 1440×900, light theme.
- Record the screen at 1080p with OBS (free), then add the voice-over.
- Use the **Natural** pace. Every number on screen is real, so read them as shown.

| Time | Screen | Voice-over |
|---|---|---|
| 0:00–0:15 | **Listen** view, empty. Type the README request and press *Hear it*. Let it run. | "A good shop assistant is already walking to the shelf before you finish your sentence, and never hands you the wrong thing. This is Anumaan." |
| 0:15–0:35 | Same run finishing: filters fill, the shelf drops to 1 product, the confidence bar crosses its mark, the commit flag appears. | "Every word, it re-reads the request into five filters and scores a confidence: the chance that exactly one product fits, times the chance no correction is still coming. When that crosses 0.975, it commits." |
| 0:35–1:00 | Click the **correction** example ("large I mean extra large"). Pause when "large" gets struck through. | "Shoppers change their minds. 'Large… I mean extra large'. The old value is struck out, and nothing was shown too early." |
| 1:00–1:20 | Click the **after the end** example ("…size 8 UK. sorry, I meant UK 9"). | "The hardest case: a correction after the request sounded finished. Committing right after a value is wrong 9.4% of the time, so Anumaan waits for the closing words." |
| 1:20–1:30 | Click the **Hinglish** example ("navy, nahi, in olive green… dikhao na"). | "It understands how India shops: 'nahi' as a correction, Hindi numbers, 'dikhao na' as the end of a request." |
| 1:30–1:40 | Press **Speak** and say: "show me maroon, size medium, oops, extra small, Tanaro kurta, under fifteen hundred, for a wedding" (say "extra small", not "XS": Chrome tends to hear "excess"). Let the words and the confidence bar move live. | "And it works by voice: any speech-to-text, word by word, the same agent." |
| 1:40–2:00 | **Replay** tab. Pick a dev request and point at the word-by-word timeline: estimate bars, the one search marker, the gold commit dot. | "Every product lookup is a counted search. Once a search returns a complete list, later words narrow it locally, so it uses exactly one search per request." |
| 2:00–2:30 | **Ledger**: dev score 43.9 vs 20.0, then switch to *Unseen wording I* and *II* (0 wrong commits). Then the risk dial. | "On the development set: 43.9 against a baseline of 20, 100% accuracy, zero wrong commits. On 1,200 requests in wording it has never seen: still zero. We could buy a little earliness with a bolder policy, but it would show shoppers wrong products, and we chose zero." |
| 2:30–2:50 | Architecture diagram (from ARCHITECTURE.md). | "No language model in the hot path: about half a millisecond per word, zero inference cost, fully reproducible. The same per-word loop runs on a live speech transcript, so it is ready for voice." |
| 2:50–3:00 | Back to Listen, cursor in the box. | "Anumaan. It finds the product before you finish, and it is never wrong about it." |

**Handy console options:** add `?theme=light` to the address to force the light theme (best for projection and video), and `?step=11` to open Listen paused at word 11 of the opening example, for a still of a request mid-way through.

**Before recording:**
1. Record in Chrome (not the Claude app's browser pane) so **Speak** works, and allow the microphone once beforehand. Do a test run of the voice line: if the recogniser mishears, re-record that shot.
2. Close other tabs and turn on Do Not Disturb.
3. Rehearse once and keep the cut under 3:00.
4. Good request to pause on for the confidence bar: "show me maroon size M, oops, XS Tanaro kurta max 1500 for a wedding". Confidence reads 0.906 after "kurta", 0.5 while "1500" might still grow, then 0.98 at "for" and it commits.
