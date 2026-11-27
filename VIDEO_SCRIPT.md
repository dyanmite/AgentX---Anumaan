# 3-minute demo video: script and shot list (take 2, narrated live)

This version is written for **narrating live while recording**. The lines are short, so you can say each one while the screen does its thing. There are about 200 words in total, so the whole video runs about **2:30** at a relaxed pace.

**Setup (do this first)**
1. Restart the console so it runs the latest code: in its terminal press Ctrl+C, then run `python console/server.py` again.
2. Open http://127.0.0.1:8765/?theme=light in **Chrome**, press F11, then **Ctrl+Shift+R**.
3. **Zoom the page to 80% (Ctrl + −)** so the Decision panel and the Word-by-word chart fit on screen.
4. Click **Fast** (next to Natural). Examples then play in about 3 seconds.
5. Open the **Ledger** tab once and wait about a minute (the Search limit table computes in the background), then go back to **Listen**.
6. Start recording (OBS or Win+G) with the mic on.

**Rule of thumb:** click, then talk while it plays. Don't wait for the animation to finish before speaking.

| ~Time | Do | Say |
|---|---|---|
| 0:00 | **Listen**. Click **Plain**. | "This is Anumaan. It finds the product *before* the shopper finishes talking, and never shows the wrong one." |
| 0:10 | Point at the **black line** in *Word by word*. | "This line is its confidence after every word. When it crosses the dashed line, it commits. Here, three words early." |
| 0:25 | Click **Correction**. Point at the struck-through "large". | "People change their minds: large, *I mean* extra large. Confidence stays low, so it isn't fooled." |
| 0:40 | Click **Late detail**. | "This sounds finished at 'kurta', but there's no size yet, so it waits for the late detail." |
| 0:55 | Click **Correction at the end**. Point at 0.91 after "size 8". | "Right after 'size 8' it's close, but below the line. Good, because the shopper corrects to size 9." |
| 1:10 | Click **Hinglish**. | "It handles Hinglish too: 'nahi', 'dikhao na'." |
| 1:20 | Press **Speak**, say the kurta line*, press **Stop**. | (Just say the request. No narration needed.) |
| 1:40 | **Ledger**. Point at 43.9 vs 20.0. | "Official score 43.9, against a baseline of 20. 100% accurate, zero wrong products." |
| 1:50 | Click **Unseen wording I**, then **II**. | "On 1,200 sentences it had never seen: still zero wrong." |
| 2:00 | Scroll to **Search limit**. | "Extra searches have an adjustable limit. It almost always needs just one." |
| 2:10 | Scroll to the **risk dial**. | "Bolder settings score slightly more but show wrong products. We chose zero." |
| 2:20 | Click **Dev set**, scroll to the top. | "No AI model, under a millisecond per word. Anumaan: it finds it before you finish." |

\* Voice line: *"show me maroon, size medium, oops, extra small, Tanaro kurta, under fifteen hundred, for a wedding"*. Say "extra small", not "XS". If it misfires, skip to the Ledger and keep going; the video works without it.

**Tips**
- One practice run first. If you stumble on a line, keep going. Natural is fine.
- If a take runs over 3:00, the easiest cut is the voice shot (about 20 s).
- Handy options: `?theme=light` forces the light theme; `?step=11` opens Listen paused at word 11.
