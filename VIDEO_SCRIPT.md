# 3-minute demo video: script and shot list (take 2)

**Setup (do this first)**
1. Restart the console so it runs the latest code: in the terminal where it runs, press Ctrl+C, then run `python console/server.py` again.
2. Open http://127.0.0.1:8765/?theme=light in **Chrome**, press F11 for full screen, then **Ctrl+Shift+R** to load the newest page.
3. **Zoom the page to 80% (Ctrl + −)** so the Decision panel and the Word-by-word chart are on screen without scrolling.
4. Open the **Ledger** tab once and wait about a minute before recording: the Search limit table is computed in the background.
5. Record at 1080p (OBS or Win+G). Use the **Natural** pace. Turn on Do Not Disturb and close other tabs.
6. Target length is **2:50**. The hard limit is 3:00. Trim the start and end in any editor.

Every number below was produced by the agent as it is now. Read numbers from the screen, not from memory.

| Time | Screen | Voice-over |
|---|---|---|
| 0:00–0:12 | **Listen**. Click **Plain**. | "A good shop assistant starts walking to the shelf before you finish your sentence, and never hands you the wrong thing. This is Anumaan." |
| 0:12–0:35 | Let it play. Point at the **black confidence line** in *Word by word*: flat, then it jumps and crosses the dashed line on "for". | "After every word it fills five filters and computes a confidence: the chance that exactly one product fits, times the chance that no correction is still coming. The moment it crosses 0.975, it commits. Here that's on 'for', three words before the shopper finished." |
| 0:35–0:55 | Click **Correction**. Point at the struck-through "large", then the line: stuck at 0.22 during "I mean extra large", then up to 0.98 at "for". | "Shoppers change their minds. 'Large, I mean extra large.' While the correction is still being spoken, confidence stays low, so nothing is shown too early. Then it commits to the extra-large shirt." |
| 0:55–1:15 | Click **Late detail**. Pause after "kurta." | "This request sounds finished at 'kurta', but no size was given, so it waits. The size arrives late, 'make sure it's L', and only then does it commit, on the right size." |
| 1:15–1:35 | Click **Correction at the end**. Point at confidence 0.91 right after "size 8". | "This is the hardest case. Right after 'size 8' confidence reaches 0.91, close but below the line. We measured that committing right after a value is wrong 9.4% of the time, and here the shopper says 'sorry, I meant UK 9'. Anumaan was still waiting." |
| 1:35–1:45 | Click **Hinglish**. | "It understands how India shops: 'nahi' as a correction, 'dikhao na' as the end of a request." |
| 1:45–2:00 | Press **Speak** and say: "show me maroon, size medium, oops, extra small, Tanaro kurta, under fifteen hundred, for a wedding". Press **Stop**. | "And it works by voice: the same agent, fed one word at a time." *(If the take goes wrong, cut this shot; the rest stands on its own.)* |
| 2:00–2:20 | **Ledger**, Dev set: score 43.9 vs 20.0, 100% accuracy, 0 wrong commits. Click **Unseen wording I**, then **II** (about 3 s each). | "Scored by the official evaluate.py: 43.9 against a baseline of 20, 100% accuracy, zero wrong products. On 1,200 requests in wording it has never seen: still zero wrong commits." |
| 2:20–2:35 | Still on Unseen wording I, scroll to **Search limit**. Point at the "None extra" row. | "Wasted searches are capped, and the cap is adjustable. It plans for one search, so it almost never needs a second. Allowing none at all costs only a little accuracy." |
| 2:35–2:45 | Scroll up to the **risk dial**. | "A bolder setting scores slightly more but shows shoppers wrong products. We chose zero." |
| 2:45–2:55 | Scroll to the top. Click **Dev set**. Hold on the score card. | "No language model and no inference cost: under a millisecond per word. Anumaan finds the product before you finish, and it is never wrong about it." |

**Before you record**
- Do one practice run with a stopwatch.
- In the voice shot, say "extra small", not "XS" (Chrome hears "XS" as "excess"). Speak at a normal pace and press Stop right after "wedding".
- Leave Replay out of this take: it doesn't fit in 3 minutes. It's in the repo for judges to explore.

**Handy console options:** `?theme=light` forces the light theme. `?step=11` opens Listen paused at word 11 of the opening example.
