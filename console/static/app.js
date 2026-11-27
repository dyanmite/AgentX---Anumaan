/* Anumaan Console: vanilla JS, no build step.
   The story on every request: LISTEN → UNDERSTAND → COMMIT → RESULT. Every visual state on
   screen is read from the agent's own trace (one row per word), never invented here. */
"use strict";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const inr = (n) => "₹" + Number(n).toLocaleString("en-IN");
const pct = (x, d = 1) => (100 * x).toFixed(d) + "%";
const plural = (n, w) => `${n} ${w}${n === 1 ? "" : /(s|sh|ch|x)$/.test(w) ? "es" : "s"}`;
const isMobile = () => matchMedia("(max-width: 760px)").matches;

const SLOTS = [
  ["category", "Category", "var(--s-category)"],
  ["colour", "Colour", "var(--s-colour)"],
  ["size", "Size", "var(--s-size)"],
  ["max_price", "Budget", "var(--s-price)"],
  ["brand", "Brand", "var(--s-brand)"],
];
const SLOT_COLOR = Object.fromEntries(SLOTS.map(([s, , c]) => [s, c]));
const TAGS = { all: "All", plain: "Plain", correction: "Corrections", late_constraint: "Late constraints", code_mixed: "Hindi–English", out_of_vocab: "Unknown words" };
const EXAMPLES = [
  ["Plain", "show me black Pacevo running shoes size nine under four thousand for my brother please"],
  ["Correction", "get me Northweft navy tshirt for under 2500, large I mean extra large for the gym"],
  ["Late detail", "do you have Tanaro green kurta. and make sure it's L size for my dad"],
  ["Hinglish", "bhaiya, dikhao Strydo hoodie in navy, nahi, in olive green, size M below 1.5k dikhao na"],
  ["Correction at the end", "I'd like Kudova sneakers below 3500 rupees, in navy, size 8 UK. sorry, I meant UK 9 for my dad"],
  ["Hindi numbers", "mujhe grey Zentrail joggers satrah sau ke andar size M chahiye please"],
];
// the catalogue has no product images: the result card shows the product's real colour
const SWATCH = {
  beige: "#D8C6A5", black: "#2B2B2B", blue: "#3E6FB5", brown: "#7A5235", gold: "#C9A23F", green: "#3F8A5A",
  grey: "#8D9094", maroon: "#7A2633", navy: "#23365E", olive: "#6E7440", pink: "#E3A2B6", red: "#C23B33",
  silver: "#C2C6CB", tan: "#C49A6C", white: "#EEEBE4", yellow: "#E6C447",
};
const TIPS = {
  score: "The official evaluate.py score: 0.4 for a correct answer plus 0.6 × earliness, minus 1 per wrong commit and 0.02 per wasted search, averaged and shown ×100.",
  earliness: "How early the correct product was committed: words before the end of the request, as a share of the request.",
  wrong: "A wrong commit means the agent showed the shopper a product and later had to change it. Each costs a full point.",
  best: "The score if every request were committed at the earliest word that makes the answer certain, with no mistakes.",
  searches: "Product lookups per request. Every search after the first is wasted and costs 0.02.",
  limit: "An adjustable cap on wasted searches. The agent enforces it itself: once the cap is reached, it narrows the products it already has instead of searching again.",
  confidence_line: "Confidence after each word. Anumaan commits the first time it crosses the dashed line.",
  confidence: "P(only one product fits) × P(no correction is still coming). Anumaan commits when this reaches the threshold.",
  latency: "Time Anumaan spends per word heard, on one CPU core. No language model is called.",
  saved: "Average number of words the shopper was still saying when the correct product was already on screen.",
  target: "The product the dataset says the shopper wanted.",
};

const ICONS = {
  check: '<path d="M5 12.5l4.2 4L19 7"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  lock: '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
  play: '<path d="M8 5.5v13l11-6.5z" fill="currentColor" stroke="none"/>',
  pause: '<path d="M8 5h3v14H8zM13 5h3v14h-3z" fill="currentColor" stroke="none"/>',
  prev: '<path d="M15 6l-6 6 6 6"/>',
  next: '<path d="M9 6l6 6-6 6"/>',
  end: '<path d="M6 6l6 6-6 6M13 6l6 6-6 6"/>',
  ear: '<path d="M7 9a5 5 0 1 1 10 0c0 3-3 4-3 7a2.5 2.5 0 0 1-5 0"/><path d="M10 10a2 2 0 1 1 4 0"/>',
  dots: '<circle cx="6" cy="12" r="1.4" fill="currentColor"/><circle cx="12" cy="12" r="1.4" fill="currentColor"/><circle cx="18" cy="12" r="1.4" fill="currentColor"/>',
  alert: '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17.5v.01"/>',
  flag: '<path d="M6 21V4M6 4h11l-2 4 2 4H6"/>',
  chev: '<path d="M6 9l6 6 6-6"/>',
  refresh: '<path d="M20 11a8 8 0 1 0-2.3 5.7M20 5v6h-6"/>',
  spark: '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5L18 18M6 18l2.5-2.5M15.5 8.5L18 6"/>',
};
const icon = (n, cls = "ico") => `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[n]}</svg>`;
const tip = (k) => `<span class="tip" tabindex="0" role="note" aria-label="${esc(TIPS[k])}" data-tip="${esc(TIPS[k])}">?</span>`;

const state = { pace: 380, meta: null, maxWasted: null };
try { const v = localStorage.getItem("anumaan-search-limit"); if (v !== null && v !== "none") state.maxWasted = +v; } catch (e) { /* default */ }
const limitLabel = (m) => (m === null ? "No limit" : m === 0 ? "None extra" : `${m} extra`);

async function api(path, body) {
  // every live run honours the chosen limit on wasted searches
  if (body && path === "/api/trace") body = { ...body, max_wasted: state.maxWasted };
  const r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || r.statusText);
  return data;
}

function fmtValue(slot, v) {
  if (v === null || v === undefined) return null;
  if (slot === "max_price") return "under " + inr(v);
  if (slot === "category" && Array.isArray(v)) return v.join(" or ");
  return String(v);
}

/* ================================================================================
   Stage: the sentence, what it understood, the shelf, the decision, the timeline
   ================================================================================ */
class Stage {
  constructor(el, { player = true } = {}) {
    this.el = el; this.run = null; this.step = 0; this.timer = null; this.prev = {}; this.withPlayer = player;
    this.collapsed = new Set(isMobile() ? ["decision", "timeline"] : []);
    this.pulsed = null;
  }

  // live: the shopper may still be talking (voice, or typing word by word)
  load(run, { animate = true, pace = state.pace, live = false } = {}) {
    this.stop();
    this.run = run; this.live = live; this.prev = {}; this.pulsed = null;
    this.build();
    if (animate) { this.step = 0; this.play(pace); } else { this.show(run.words.length); }
  }

  play(pace = state.pace) {
    this.stop();
    this.pace = pace;
    if (this.step >= this.run.words.length) this.step = 0;
    const tick = () => {
      if (!this.run || this.step >= this.run.words.length) { this.stop(); return; }
      this.show(this.step + 1, true);
      this.timer = setTimeout(tick, pace);
    };
    this.timer = -1;
    tick();
  }

  stop() { clearTimeout(this.timer); this.timer = null; if (this.run) this.renderPlayer(); }
  playing() { return this.timer !== null; }

  build() {
    const col = (k) => (this.collapsed.has(k) ? " collapsed" : "");
    const head = (k, title, aside = "") => `<button type="button" class="cell-head" data-toggle="${k}" aria-expanded="${!this.collapsed.has(k)}">
        <span>${title}</span><span style="display:flex;gap:10px;align-items:center">${aside}${icon("chev", "ico chev")}</span></button>`;
    this.el.innerHTML = `
      <div class="panel">
        <ol class="flow" data-part="flow" aria-label="Progress"></ol>
        <div class="sec">
          <div class="utter-head">
            <span class="legend">${SLOTS.map(([s, l, c]) => `<span data-slot="${s}" style="--c:${c}">${l === "Budget" ? "budget" : l.toLowerCase()}</span>`).join("")}
              <span class="corr">correction</span></span>
            ${this.withPlayer ? `<div class="player" data-part="player"></div>` : ""}
          </div>
          <div class="utter" data-part="utter"></div>
          <div class="banner" data-part="banner" role="status"></div>
        </div>
        <div class="cells">
          <section class="cell c-shelf"><div class="cell-head" style="cursor:default"><span>Result</span><span class="aside" data-part="shelf-tag"></span></div><div data-part="shelf"></div></section>
          <section class="cell c-slots collapsible${col("slots")}" data-col="slots">${head("slots", "What it understood")}<div class="cell-body slots" data-part="slots"></div></section>
          <section class="cell c-decision collapsible${col("decision")}" data-col="decision">${head("decision", "Decision")}<div class="cell-body" data-part="decision"></div></section>
        </div>
        <section class="sec collapsible${col("timeline")}" data-col="timeline">
          ${head("timeline", "Word by word", `<span class="tl-key aside">
            <span><i style="background:color-mix(in srgb, var(--accent) 72%, var(--surface))"></i>products left (taller = fewer)</span>
            <span><i style="border:1.5px solid var(--ink-2)"></i>search</span>
            <span><i style="background:var(--gold)"></i>commit</span>
            <span><i style="background:var(--clay)"></i>correction</span>
            <span><i class="ln"></i>confidence</span></span>`)}
          <div class="cell-body"><div class="tl" data-part="tl"></div><div class="tl-axis" data-part="axis"></div></div>
        </section>
        <div class="sec summary" data-part="final"></div>
      </div>`;
    this.part = (k) => $(`[data-part="${k}"]`, this.el);
    // the confidence line is drawn in pixels: redraw when the chart changes width (resize, expand)
    if (window.ResizeObserver) {
      let lastW = 0;
      new ResizeObserver(([e]) => { const w = Math.round(e.contentRect.width); if (w !== lastW) { lastW = w; if (this.run) this.renderTimeline(); } }).observe(this.part("tl"));
    }

    // sentence ⇄ filters: hovering either lights up both
    const light = (slot, on) => $$(`[data-slot="${slot}"]`, this.el).forEach((x) => x.classList.toggle("lit", on));
    const slotOf = (e) => e.target.closest?.("[data-slot]")?.dataset.slot;
    this.el.onmouseover = (e) => { const s = slotOf(e); if (s) light(s, true); };
    this.el.onmouseout = (e) => { const s = slotOf(e); if (s) light(s, false); };
    this.el.onfocusin = (e) => { const s = slotOf(e); if (s) light(s, true); };
    this.el.onfocusout = (e) => { const s = slotOf(e); if (s) light(s, false); };
    this.el.onclick = (e) => {
      const t = e.target.closest("[data-toggle]");
      if (t && isMobile()) {
        const k = t.dataset.toggle, sec = t.closest(".collapsible");
        const now = !sec.classList.toggle("collapsed");
        t.setAttribute("aria-expanded", String(now));
        now ? this.collapsed.delete(k) : this.collapsed.add(k);
      }
      const a = e.target.closest("[data-a]")?.dataset.a;
      if (a) this.control(a);
    };
  }

  control(a) {
    const n = this.run.words.length;
    if (a === "toggle") { this.playing() ? this.stop() : this.play(this.pace || state.pace); return; }
    this.stop();
    if (a === "back") this.show(this.step - 1);
    if (a === "fwd") this.show(this.step + 1);
    if (a === "end") this.show(n);
  }

  ended() { return !this.live && this.step === this.run.words.length; }

  show(step, entering = false) {
    const n = this.run.words.length;
    const from = this.step || 0;
    this.step = Math.max(1, Math.min(step, n));
    const row = this.run.rows[this.step - 1];
    const lastRow = this.run.rows[n - 1];
    // nothing recognisable as a category or brand, but content words it didn't know: not sold here
    this.offCatalogue = !lastRow.slots.category && !lastRow.slots.brand && (this.run.unknown || []).length > 0;
    // the commit moment plays whenever we arrive at it moving forward
    const pulse = !!row.commit && from < this.step;
    this.renderFlow(row);
    this.renderUtter(row, entering, pulse);
    this.renderBanner(row);
    this.renderSlots(row);
    this.renderShelf(row, pulse);
    this.renderDecision(row);
    this.renderTimeline();
    this.renderFinal();
    this.renderPlayer();
  }

  renderPlayer() {
    const el = this.part && this.part("player");
    if (!el || !this.run) return;
    const n = this.run.words.length, t = this.step, cw = this.run.final.commit_word;
    el.innerHTML = `
      <div class="ctl" role="group" aria-label="Playback">
        <button class="btn sm icon" data-a="back" aria-label="Previous word" ${t <= 1 ? "disabled" : ""}>${icon("prev")}</button>
        <button class="btn sm icon play" data-a="toggle" aria-label="${this.playing() ? "Pause" : "Play"}">${icon(this.playing() ? "pause" : "play")}</button>
        <button class="btn sm icon" data-a="fwd" aria-label="Next word" ${t >= n ? "disabled" : ""}>${icon("next")}</button>
        <button class="btn sm icon" data-a="end" aria-label="Show the whole request" data-tip="Show all" ${t >= n ? "disabled" : ""}>${icon("end")}</button>
      </div>
      <div class="prog" role="slider" tabindex="0" aria-label="Word" aria-valuemin="1" aria-valuemax="${n}" aria-valuenow="${t}">
        <i style="width:${(100 * t / n).toFixed(1)}%"></i>${cw && t >= cw ? `<em style="left:${(100 * cw / n).toFixed(1)}%" title="committed at word ${cw}"></em>` : ""}</div>
      <span class="pos">word ${t}/${n}</span>`;
    const prog = $(".prog", el);
    prog.onclick = (e) => { const r = prog.getBoundingClientRect(); this.stop(); this.show(Math.ceil(n * (e.clientX - r.left) / r.width)); };
    prog.onkeydown = (e) => {
      if (e.key === "ArrowRight") { e.preventDefault(); this.stop(); this.show(t + 1); }
      if (e.key === "ArrowLeft") { e.preventDefault(); this.stop(); this.show(t - 1); }
    };
  }

  renderFlow(row) {
    const run = this.run, n = run.words.length, done = this.ended();
    const filled = SLOTS.filter(([s]) => row.slots[s] !== null && row.slots[s] !== undefined).length;
    const committed = row.committed && !row.commit_broken;
    const cw = run.final.commit_word;
    const p = committed || done ? (run.final.product || null) : null;
    const steps = [
      ["Listen", `word ${this.step} of ${n}${this.live ? "+" : ""}`, true, !filled],
      ["Understand", `${filled} of 5 filters`, filled > 0 && (committed || done), filled > 0 && !committed && !done],
      ["Commit", committed ? `locked at “${run.words[cw - 1]}”` : done ? "no early commit" : row.gate.unique ? "one fits, checking" : "waiting", committed, !committed && !done && filled > 0 && row.gate.unique],
      ["Result", done && this.offCatalogue ? "no match in this store" : p ? p.title : done ? "none" : "not yet", done, committed && !done],
    ];
    this.part("flow").innerHTML = steps.map(([t, s, isDone, active], i) =>
      `<li class="${isDone ? "done" : ""}${active ? " active" : ""}${i === 2 ? " c-commit" : ""}"><span class="n">${isDone ? icon(i === 2 ? "lock" : "check", "ico") : i + 1}</span>
        <span><span class="t">${t}</span><span class="s">${esc(s)}</span></span></li>`).join("");
    $$(".flow .n .ico", this.el).forEach((x) => { x.style.width = "13px"; x.style.height = "13px"; });
  }

  renderUtter(row, entering, pulse) {
    const run = this.run, n = run.words.length, t = this.step;
    const commitWord = run.final.commit_word;
    const earliest = run.gold?.earliest;
    const overridden = new Set();
    for (const [slot] of SLOTS) {
      for (const m of row.history[slot] || []) {
        if (!m.current && !m.negated) for (let w = m.words[0]; w <= m.words[1]; w++) overridden.add(w);
      }
    }
    let html = "";
    for (let i = 1; i <= n; i++) {
      const cls = ["w"];
      let attrs = "";
      if (i > t) cls.push("future");
      else {
        const role = row.roles[String(i)];
        if (role && SLOT_COLOR[role]) attrs = ` data-slot="${role}" style="--c:${SLOT_COLOR[role]}" tabindex="0" title="${esc(SLOTS.find(([s]) => s === role)[1])}"`;
        else if (role && role !== "other") cls.push("r-" + role);
        if (overridden.has(i)) cls.push("overridden");
        if (i === t && !this.ended()) cls.push("now");
        if (entering && i === t) cls.push("enter");
      }
      let flag = "";
      const atCommit = commitWord && i === commitWord && t >= commitWord;
      const atEarliest = earliest && i === earliest && earliest < n && t >= earliest;
      if (atCommit) { cls.push("at-commit"); if (pulse && i === t) cls.push("pulse"); }
      if (atCommit) flag += `<span class="flag commit">${icon("lock")}${atEarliest ? "Committed · earliest possible" : "Committed"}</span>`;
      if (atEarliest && !atCommit) flag += `<span class="flag earliest">earliest possible</span>`;
      html += `<span class="${cls.join(" ")}"${attrs}>${esc(run.words[i - 1])}${flag}</span>`;
    }
    this.part("utter").innerHTML = html;
  }

  renderBanner(row) {
    const run = this.run, n = run.words.length, el = this.part("banner");
    const cw = run.final.commit_word;
    if (row.commit_broken) {
      el.className = "banner warn";
      el.innerHTML = `${icon("alert")}<span>A correction arrived after the commit, so the shown product no longer fits. Anumaan re-checks the final answer.</span>`;
    } else if (row.committed && cw) {
      const early = n - cw;
      el.className = "banner commit";
      const when = this.live ? "" : early ? `, ${plural(early, "word")} before the shopper finished` : ", on the final word";
      el.innerHTML = `${icon("lock")}<span><b>Anumaan committed</b> at “${esc(run.words[cw - 1])}”, word ${cw} of ${n}${when}. The result is final.</span>`;
    } else if (this.ended() && this.offCatalogue) {
      el.className = "banner miss";
      el.innerHTML = `${icon("alert")}<span><b>Nothing in this store matches</b> ${this.run.unknown.slice(0, 4).map((w) => `“${esc(w)}”`).join(", ")}. The practice catalogue only has fashion and lifestyle products from made-up brands, so Anumaan never committed. The card below is just the closest keyword match, not an answer.</span>`;
    } else if (this.ended()) {
      el.className = "banner info";
      el.innerHTML = `${icon("flag")}<span>No early commit on this request: the answer was confirmed after the last word.</span>`;
    } else { el.className = "banner"; el.innerHTML = ""; }
  }

  renderSlots(row) {
    let html = "";
    for (const [slot, label, color] of SLOTS) {
      const v = fmtValue(slot, row.slots[slot]);
      const was = (row.history[slot] || []).filter((m) => !m.current && !m.negated);
      const excl = row.exclusions[slot] || [];
      const changed = this.prev[slot] !== undefined && this.prev[slot] !== v && v !== null;
      const wasVals = [...new Set(was.map((m) => fmtValue(slot, m.value)))].filter((x) => x !== v);
      html += `<div class="slot${changed ? " changed" : ""}${v !== null ? " has" : ""}" data-slot="${slot}" style="--c:${color}"${v !== null ? ' tabindex="0"' : ""}>
        <div class="k"><i></i>${label}</div>
        <div class="v">${v === null ? `<span class="none">not said yet</span>` : `<span class="vchip">${esc(v)}</span>`}
          ${wasVals.length ? `<span class="badge-c">corrected</span><span class="was">was ${wasVals.map((x) => `<s>${esc(x)}</s>`).join(" ")}</span>` : ""}
          ${excl.map((x) => `<span class="not">not ${esc(fmtValue(slot, x))}</span>`).join("")}</div></div>`;
      this.prev[slot] = v;
    }
    this.part("slots").innerHTML = html;
  }

  renderShelf(row, pulse) {
    const run = this.run, N = run.catalogue_size, done = this.ended();
    const committed = row.committed && !row.commit_broken ? row.committed : null;
    const finalId = done ? run.final.final : null;
    let html;
    const c = row.candidate_count;
    const known = !(c === null || c === undefined);
    const heroId = committed || (known && c === 1 ? row.candidates[0].product_id : null) || finalId;
    const hero = heroId ? (row.candidates.find((p) => p.product_id === heroId) || (heroId === finalId ? run.final.product : null)) : null;
    if (hero) {
      const g = run.gold;
      let st;
      if (done && this.offCatalogue) st = `<span class="chip warn">${icon("alert")}Closest match only</span>`;
      else if (done && g) st = g.correct ? `<span class="chip good">${icon("check")}Matches target</span>` : `<span class="chip bad">${icon("x")}Not the target</span>`;
      else if (committed) st = `<span class="chip gold">${icon("lock")}Committed</span>`;
      else if (done) st = `<span class="chip">Final answer</span>`;
      else st = `<span class="chip">${icon("dots")}Only match · checking</span>`;
      const locked = committed && !done ? " locked" : committed && done && (!g || g.correct) ? " locked" : "";
      const tag = known ? `${c} of ${N.toLocaleString("en-IN")} fit` : "confirmed at the end";
      html = `<div class="result${locked}${pulse ? " lock-in" : ""}${done && this.offCatalogue ? " miss" : ""}${done && g && !g.correct ? " target-miss" : ""}" style="--pc:${SWATCH[hero.colour] || "#999"}">
          <div class="art"><span class="cat">${esc(hero.category)}</span><span class="state">${st}</span></div>
          <div class="body"><div class="ttl">${esc(hero.title)}</div>
            <div class="attrs"><span class="chip">${esc(hero.brand)}</span><span class="chip">${esc(hero.colour)}</span>${hero.size ? `<span class="chip">size ${esc(hero.size)}</span>` : ""}</div>
            <div class="rfoot"><span class="price">${inr(hero.price)}</span><span class="pid">${esc(hero.product_id)} · ${esc(tag)}</span></div></div></div>`;
    } else if (!known) {
      const why = !row.gate.filters ? "Listening for enough detail to search." :
        row.open ? "Holding the search: " + row.open_reason + "." : "No search yet. It runs once the shopper moves on, so one search is usually enough.";
      const est = row.estimate;
      const none = Object.values(row.slots).every((x) => x === null);
      const words = none ? "any of them" : est <= 3 ? "a handful" : est <= 15 ? "a dozen or so" : est <= 60 ? "a few dozen" : est <= 300 ? "a few hundred" : "most of them";
      html = `<div class="count"><span class="big">${N.toLocaleString("en-IN")}</span><span class="of">products</span>
              <span class="what">in the catalogue · no search spent yet</span></div>
              <div class="shelf-note">Roughly ${words} could fit so far. ${esc(why)}</div>`;
    } else {
      html = `<div class="count"><span class="big">${c}</span><span class="of">of ${N.toLocaleString("en-IN")}</span>
              <span class="what">${c === 0 ? "nothing fits yet: some words did not match the catalogue" : "products fit everything heard. It needs one more detail to choose."}</span></div>
              <div class="shelf${row.candidates.length > 4 ? " many" : ""}">${row.candidates.map((p) => this.prodRow(p)).join("")}</div>`;
    }
    this.part("shelf").innerHTML = html;
    const used = this.searchesAt(row);
    this.part("shelf-tag").textContent = used ? plural(used, "search") + " used" : "no search yet";
  }

  /* Searches spent so far. Once the request has ended, this includes the final check search,
     which the per-word rows don't carry, so it matches the "Searches" tile below. */
  searchesAt(row) {
    return this.ended() ? Math.max(row.searches, this.run.final.searches || 0) : row.searches;
  }

  prodRow(p) {
    const target = this.run.gold && p.product_id === this.run.gold.target;
    const meta = [p.brand, p.colour, p.size ? "size " + p.size : null].filter(Boolean).join(" · ");
    return `<div class="prod${target ? " target" : ""}" style="--pc:${SWATCH[p.colour] || "#999"}"><span class="sw"></span>
      <div class="t">${esc(p.title)}</div><div class="m">${esc(meta)}</div><div class="p">${inr(p.price)}</div></div>`;
  }

  renderDecision(row) {
    const g = { ...row.gate };
    const done = this.ended(), run = this.run, n = run.words.length, cw = run.final.commit_word;
    if (done) { g.settled = true; g.tail = true; }
    const filled = SLOTS.filter(([s]) => row.slots[s] !== null && row.slots[s] !== undefined).map(([, l]) => l.toLowerCase());
    const checks = [
      [g.filters, "Enough detail heard", filled.length ? filled.join(", ") : "nothing yet"],
      [g.settled, "Nothing left unsaid", done ? "the request is complete" : g.settled ? "no value is still being spoken" : row.open_reason],
      [g.tail, "The shopper has moved on", done ? "the request is complete" : g.tail ? "after a " + row.stage : "waiting for a closing word"],
      [g.unique, "Exactly one product fits", row.candidate_count === null ? (done ? "checked by the final search" : "not searched yet") : plural(row.candidate_count, "product")],
    ];
    let v, ic, say, sub;
    if (row.commit_broken) { v = "warn"; ic = "alert"; say = "The answer changed after the commit"; sub = "A late correction overruled the shown product."; }
    else if (row.committed) { v = "commit"; ic = "lock"; say = "Committed. The result is final."; sub = `Locked at “${run.words[cw - 1]}”${this.live ? "" : n - cw ? `, ${plural(n - cw, "word")} early` : ", the final word"}.`; }
    else if (done && this.offCatalogue) { v = "miss"; ic = "alert"; say = "No match in this catalogue"; sub = "Nothing fits what was asked, so it never committed and never showed a wrong product early."; }
    else if (done) { v = ""; ic = "flag"; say = "Request finished"; sub = run.final.how; }
    else if (!g.filters) { v = "wait"; ic = "ear"; say = "Listening"; sub = "Not enough detail to narrow the shelf yet."; }
    else if (!g.settled) { v = "wait"; ic = "dots"; say = "Waiting for the value to finish"; sub = row.open_reason.charAt(0).toUpperCase() + row.open_reason.slice(1) + "."; }
    else if (row.candidate_count > 1) { v = "wait"; ic = "dots"; say = `${row.candidate_count} products still fit`; sub = "It needs another detail before it can choose."; }
    else if (g.unique && !g.tail) { v = "wait"; ic = "dots"; say = "One product fits. Holding a word."; sub = "A correction could still follow the last value."; }
    else { v = "wait"; ic = "ear"; say = "Listening"; sub = "It commits once the request moves past its filters."; }
    const conf = done ? null : row.confidence;
    const confHtml = conf === null || conf === undefined ? "" :
      `<div class="conf${conf >= row.threshold ? " ok" : ""}"><div class="conf-l"><span>Confidence${tip("confidence")} <b>${conf.toFixed(2)}</b></span>
       <span class="thr">commits at ${row.threshold}</span></div>
       <div class="cbar"><i style="width:${Math.min(100, conf * 100).toFixed(1)}%"></i><em style="left:${(row.threshold * 100).toFixed(1)}%"></em></div></div>`;
    const used = this.searchesAt(row);
    const dots = Array.from({ length: Math.max(3, used) }, (_, i) => `<b class="${i < used ? "on" : ""}"></b>`).join("");
    this.part("decision").innerHTML = `
      <div class="verdict ${v}"><span class="vi">${icon(ic)}</span><div><div class="say">${esc(say)}</div><div class="sub">${esc(sub)}</div></div></div>
      ${confHtml}
      <ul class="checks">${checks.map(([ok, t, s]) => `<li class="${ok ? "ok" : ""}"><span class="c">${icon("check")}</span><span>${t}<small>${esc(s)}</small></span></li>`).join("")}</ul>
      <div class="meter">${dots}<span style="margin-left:6px">${plural(used, "search")} used${run.max_wasted === null || run.max_wasted === undefined ? "" : ` · limit ${1 + run.max_wasted}`}</span>${tip("searches")}</div>`;
  }

  renderTimeline() {
    const run = this.run, N = run.catalogue_size, n = run.words.length;
    const cw = run.final.commit_word;
    const corrWords = new Set();
    run.rows.forEach((r) => (r.events || []).forEach(([w, kind]) => { if (kind === "correction") corrWords.add(w); }));
    let html = "";
    run.rows.forEach((r, i) => {
      const t = i + 1;
      const c = r.candidate_count;
      const known = !(c === null || c === undefined);
      const v = known ? c : Math.max(r.estimate, 1);
      const h = 6 + 70 * (1 - Math.log(Math.min(Math.max(v, 1), N)) / Math.log(N));
      const cls = ["col"];
      if (t <= this.step) cls.push(known ? "known" : "seen");
      if (t === this.step) cls.push("cur");
      if (t === cw && t <= this.step) cls.push("is-commit");
      // markers appear only once that word has been heard: no spoilers mid-request
      const seen = t <= this.step;
      const mk = seen ? `${r.searched ? '<i class="s"></i>' : ""}${t === cw ? '<i class="c"></i>' : ""}${corrWords.has(t) ? '<i class="x"></i>' : ""}` : "";
      const what = known ? plural(c, "product") + " fit" : `about ${Math.round(r.estimate)} could fit (estimate)`;
      html += `<div class="${cls.join(" ")}" data-t="${t}" title="${esc(`“${run.words[i]}”: ${what}`)}"><div class="mk">${mk}</div><div class="bar-v" style="height:${h}px"></div></div>`;
    });
    const tl = this.part("tl");
    tl.innerHTML = html + this.confLine();
    tl.onclick = (e) => { const col = e.target.closest(".col"); if (col) { this.stop(); this.show(+col.dataset.t); } };
    const shownCw = cw && this.step >= cw ? cw : null;
    this.part("axis").innerHTML = `<span>word 1</span><span>${shownCw ? `committed at word ${cw}` + (this.live ? "" : `, ${plural(n - cw, "word")} before the end`) : this.live || this.step < n ? "listening…" : "no early commit"}</span><span>word ${n}</span>`;
  }

  /* Confidence after each word heard so far, drawn over the bars, with the commit threshold dashed.
     Shown up to the current word only, so it rises as the request plays. */
  confLine() {
    const run = this.run, rows = run.rows, n = rows.length, tl = this.part("tl");
    const W = tl.clientWidth, H = tl.clientHeight;
    if (!W || !H || !n) return "";
    const gap = 5, w = (W - gap * (n - 1)) / n;
    const top = 14, bot = H - 4;                     // keep clear of the markers row
    const y = (c) => bot - (bot - top) * Math.max(0, Math.min(1, c || 0));
    const x = (i) => i * (w + gap) + w / 2;
    const thr = rows.find((r) => r.threshold)?.threshold ?? 0.975;
    const upto = Math.min(this.step, n);
    const pts = rows.slice(0, upto).map((r, i) => [x(i), y(r.confidence)]);
    const path = pts.map(([a, b], i) => `${i ? "L" : "M"}${a.toFixed(1)},${b.toFixed(1)}`).join(" ");
    const cw = run.final.commit_word;
    const dots = pts.map(([a, b], i) => `<circle cx="${a.toFixed(1)}" cy="${b.toFixed(1)}" r="${i + 1 === cw ? 4.5 : 2.6}" class="${i + 1 === cw ? "c" : (rows[i].confidence || 0) >= thr ? "ok" : ""}"/>`).join("");
    const last = pts[pts.length - 1];
    const val = last ? `<text x="${Math.min(last[0] + 7, W - 34).toFixed(1)}" y="${(last[1] - 6).toFixed(1)}" class="v">${(rows[upto - 1].confidence || 0).toFixed(2)}</text>` : "";
    return `<svg class="conf-line" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true">
      <line x1="0" x2="${W}" y1="${y(thr)}" y2="${y(thr)}" class="thr"/>
      <text x="2" y="${y(thr) - 4}" class="thr-l">commits at ${thr}</text>
      ${pts.length > 1 ? `<path d="${path}" class="halo"/><path d="${path}" class="ln"/>` : ""}${dots}${val}</svg>`;
  }

  renderFinal() {
    const run = this.run, n = run.words.length, el = this.part("final");
    if (!this.ended()) { el.innerHTML = ""; return; }
    const f = run.final, p = f.product;
    const tile = (cls, k, v, ic, t) => `<div class="tile ${cls}"><span class="k">${k}${t ? tip(t) : ""}</span><span class="v">${ic ? icon(ic) : ""}<span>${v}</span></span></div>`;
    if (run.gold) {
      const g = run.gold, best = g.earliest ? n - g.earliest : 0;
      el.innerHTML = [
        tile(g.correct ? "good" : "bad", "Final answer", g.correct ? "Matches target" : "Target was " + esc(g.target), g.correct ? "check" : "x", "target"),
        tile(g.wrong_commits ? "bad" : "good", "Wrong commits", g.wrong_commits ? plural(g.wrong_commits, "wrong commit") : "None", g.wrong_commits ? "alert" : "check", "wrong"),
        tile(g.early_words ? "warn" : "", "Committed early", `${plural(g.early_words, "word")} <small class="muted">· best ${best}</small>`, g.early_words ? "lock" : "", "earliness"),
        tile(g.correct && !g.wrong_commits ? "good" : "", "Request score", `${g.score}`, "", "score"),
      ].join("");
    } else {
      el.innerHTML = [
        this.offCatalogue
          ? tile("wide warn", "Final answer", `No match in this store <small class="muted">· closest: ${p ? esc(p.title) : "none"}</small>`, "alert")
          : tile("wide", "Final answer", p ? `${esc(p.title)} <small class="muted">· ${inr(p.price)}</small>` : "none"),
        tile(f.commit_word && n - f.commit_word ? "warn" : "", "Committed early", f.commit_word && n - f.commit_word ? plural(n - f.commit_word, "word") + " before the end" : f.commit_word ? "on the final word" : "at the end", f.commit_word ? "lock" : ""),
        tile("", "Searches", plural(f.searches, "search"), "", "searches"),
      ].join("");
    }
  }
}

/* ================================================================================
   Listen
   ================================================================================ */
const listenStage = new Stage($("#listen-stage"));

function autosize() { const t = $("#ask-text"); t.style.height = "auto"; t.style.height = t.scrollHeight + "px"; }

function initListen() {
  $("#examples").innerHTML = `<span class="lbl">Try</span>` + EXAMPLES.map(([k, t], i) =>
    `<button type="button" data-i="${i}" data-tip="${esc(t)}">${esc(k)}</button>`).join("");
  $("#examples").onclick = (e) => {
    const b = e.target.closest("button"); if (!b) return;
    $$("#examples button").forEach((x) => x.classList.toggle("on", x === b));
    $("#ask-text").value = EXAMPLES[+b.dataset.i][1];
    autosize();
    hear();
  };
  $("#ask").onsubmit = (e) => { e.preventDefault(); hear(); };
  $("#ask-text").addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); hear(); } });
  $$(".pace button").forEach((b) => b.onclick = () => {
    $$(".pace button").forEach((x) => x.setAttribute("aria-checked", String(x === b)));
    state.pace = +b.dataset.pace;
  });
  let pending = null;
  $("#ask-text").addEventListener("input", (e) => {
    autosize();
    $$("#examples button").forEach((x) => x.classList.remove("on"));
    if (!$("#live").checked) return;
    const v = e.target.value;
    if (!/\s$/.test(v) || !v.trim()) return;
    clearTimeout(pending);
    pending = setTimeout(async () => {
      try { listenStage.load(await api("/api/trace", { text: v.trim() }), { animate: false, live: true }); } catch (err) { /* keep typing */ }
    }, 60);
  });
  const sel = $("#search-limit");
  sel.innerHTML = (state.meta.search_limits || [null]).map((m) => `<option value="${m === null ? "none" : m}">${limitLabel(m)}</option>`).join("");
  sel.value = state.maxWasted === null ? "none" : String(state.maxWasted);
  sel.onchange = () => setSearchLimit(sel.value === "none" ? null : +sel.value);
  const m = state.meta;
  if (m.categories) {
    $("#store-hint").innerHTML = `<summary>${icon("spark")}What can I ask for?</summary>
      <p>This is the challenge's practice store: ${m.catalogue_size.toLocaleString("en-IN")} fashion and lifestyle products from made-up brands. No laptops, phones, or real brands like Nike or Asus.</p>
      <p><b>Products:</b> ${m.categories.map(esc).join(", ")}</p>
      <p><b>Brands:</b> ${m.brands.map(esc).join(", ")}</p>
      <p><b>Colours, sizes, budgets:</b> any colour, sizes like S/M/L/XL or 6–11, and a budget such as “under 2500”, “below 1.5k” or “satrah sau ke andar”.</p>`;
  }
  // open on a finished example rather than an empty page
  $("#ask-text").value = EXAMPLES[1][1];
  $$("#examples button")[1].classList.add("on");
  autosize();
  // ?step=N opens paused at word N (handy for screenshots and the video storyboard)
  const at = +new URLSearchParams(location.search).get("step");
  api("/api/trace", { text: EXAMPLES[1][1] }).then((run) => { listenStage.load(run, { animate: false }); if (at) listenStage.show(at); })
    .catch((err) => showStageError($("#listen-stage"), err));
}

function showStageError(el, err) {
  el.innerHTML = `<div class="panel error"><p>${icon("alert")} Couldn't run the agent: ${esc(err.message)}</p>
    <button class="btn sm" type="button" onclick="location.reload()">${icon("refresh")}Try again</button></div>`;
}

/* Voice: any speech-to-text works, because the agent only needs words in order. This uses the
   browser's own recogniser (Chrome / Edge). The last interim word is held back because the
   recogniser may still change it.
   A word the agent has heard is never taken back. Chrome sometimes rewrites earlier words when it
   finalises a phrase (it once dropped "Tanaro kurta" after the agent had already committed on it),
   and re-running on that rewrite would make a final answer vanish. So the agent's input only ever
   grows: when the recogniser revises the past, only the genuinely new words at the end are added.
   This is how a streaming agent hears speech anyway: one word at a time, no rewinds. */
const norm = (w) => w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
function extendHeard(heard, latest) {
  if (!heard.length) return latest.slice();
  // align the end of what was heard with the latest transcript (last two words, then one)
  for (const k of [2, 1]) {
    if (heard.length < k) continue;
    const tail = heard.slice(-k).map(norm);
    for (let i = latest.length - k; i >= 0; i--) {
      if (tail.every((w, j) => norm(latest[i + j]) === w)) return heard.concat(latest.slice(i + k));
    }
  }
  return heard.concat(latest.slice(heard.length)); // no overlap found: fall back to position
}
function initVoice() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const btn = $("#mic"), note = $("#voice-note"), box = $("#ask-text");
  const say = (msg, err = false) => { note.classList.toggle("err", err); note.innerHTML = msg ? `${err ? icon("alert") : icon("ear")}<span>${esc(msg)}</span>` : ""; };
  if (!SR) {
    btn.disabled = true;
    btn.dataset.tip = "Voice needs Chrome or Edge";
    return;
  }
  let rec = null, on = false, failed = false, finals = "", lastSent = "", pending = null, heard = [];
  const send = (text, live = true) => {
    if (!text || (live && text === lastSent)) return;
    lastSent = text;
    clearTimeout(pending);
    pending = setTimeout(async () => {
      try { listenStage.load(await api("/api/trace", { text }), { animate: false, live }); } catch (err) { /* keep listening */ }
    }, 40);
  };
  const setOn = (v) => {
    on = v;
    btn.classList.toggle("on", v);
    btn.setAttribute("aria-pressed", String(v));
    btn.querySelector("span").textContent = v ? "Stop" : "Speak";
  };
  btn.onclick = () => {
    if (on) { rec.stop(); return; }
    rec = new SR();
    rec.lang = "en-IN";
    rec.continuous = true;
    rec.interimResults = true;
    finals = ""; lastSent = ""; failed = false; heard = [];
    box.value = ""; autosize();
    $$("#examples button").forEach((x) => x.classList.remove("on"));
    rec.onresult = (e) => {
      let interim = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) finals += t + " "; else interim += t;
      }
      const words = (finals + interim).replace(/\s+/g, " ").trim().split(" ").filter(Boolean);
      const held = interim.trim() ? words.pop() : null;
      heard = extendHeard(heard, words);
      box.value = heard.concat(held ? [held] : []).join(" "); autosize();
      send(heard.join(" "));
    };
    rec.onerror = (e) => {
      failed = true;
      say({
        "not-allowed": "Microphone access was blocked. Allow it from the address bar, then try again.",
        "service-not-allowed": "This browser does not allow speech recognition here. Try Chrome or Edge.",
        "network": "Speech recognition needs an internet connection: the browser sends the audio to its speech service.",
        "no-speech": "Didn't catch anything. Press Speak and try again.",
        "audio-capture": "No microphone was found.",
      }[e.error] || `Voice stopped (${e.error}).`, true);
    };
    rec.onend = () => {
      setOn(false);
      // once the speaker stops, the held-back word on screen counts as heard too
      const shown = box.value.trim().split(" ").filter(Boolean);
      heard = extendHeard(shown, finals.replace(/\s+/g, " ").trim().split(" ").filter(Boolean));
      const text = heard.join(" ");
      box.value = text; autosize();
      if (text) send(text, false);
      if (!failed) say(text ? "Done. The final answer is checked against everything you said." : "");
    };
    try {
      rec.start();
      setOn(true);
      say("Listening. Speak your request; Anumaan reads it word by word as you talk.");
    } catch (err) {
      say("Couldn't start the microphone: " + err.message, true);
    }
  };
}

/* The adjustable limit on wasted searches. It applies everywhere: typed, spoken, replayed. */
function setSearchLimit(m) {
  state.maxWasted = m;
  try { localStorage.setItem("anumaan-search-limit", m === null ? "none" : String(m)); } catch (e) { /* not saved */ }
  const sel = $("#search-limit"); if (sel) sel.value = m === null ? "none" : String(m);
  // re-run what is on screen under the new limit
  const text = $("#ask-text").value.trim();
  if (text && listenStage.run) api("/api/trace", { text }).then((run) => listenStage.load(run, { animate: false })).catch(() => {});
  if (replay.current) openReplay(replay.current);
  if ($("#view-ledger").classList.contains("on")) renderLimits();
}

async function hear() {
  const text = $("#ask-text").value.trim();
  if (!text) { $("#ask-text").focus(); return; }
  const btn = $("#play");
  btn.classList.add("is-loading"); btn.disabled = true;
  try { listenStage.load(await api("/api/trace", { text }), { animate: true, pace: state.pace }); }
  catch (err) { showStageError($("#listen-stage"), err); }
  finally { btn.classList.remove("is-loading"); btn.disabled = false; }
}

/* ================================================================================
   Replay
   ================================================================================ */
const replayStage = new Stage($("#replay-stage"));
const replay = { set: "dev", tag: "all", q: "", list: [], status: {}, current: null };

async function initReplay() {
  const sel = $("#replay-set");
  sel.innerHTML = Object.entries(state.meta.datasets).map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join("");
  sel.onchange = () => loadReplaySet(sel.value);
  $("#replay-filter").oninput = (e) => { replay.q = e.target.value.toLowerCase(); renderReplayList(); };
  $("#replay-tags").innerHTML = Object.entries(TAGS).map(([k, v]) => `<button type="button" data-tag="${k}" class="${k === "all" ? "on" : ""}" aria-pressed="${k === "all"}">${v}</button>`).join("");
  $("#replay-tags").onclick = (e) => {
    const b = e.target.closest("button"); if (!b) return;
    replay.tag = b.dataset.tag;
    $$("#replay-tags button").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", String(x === b)); });
    renderReplayList();
  };
  const list = $("#replay-list");
  list.onclick = (e) => {
    if (e.target.closest("[data-clear]")) { replay.q = ""; replay.tag = "all"; $("#replay-filter").value = ""; $$("#replay-tags button").forEach((x) => x.classList.toggle("on", x.dataset.tag === "all")); renderReplayList(); return; }
    const li = e.target.closest("li[data-id]"); if (li) openReplay(li.dataset.id);
  };
  list.onkeydown = (e) => { const li = e.target.closest("li[data-id]"); if (li && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); openReplay(li.dataset.id); } };
  await loadReplaySet("dev");
}

async function loadReplaySet(set) {
  replay.set = set;
  $("#replay-list").innerHTML = Array.from({ length: 6 }, () => `<li class="skel-row"><span class="skel" style="width:92%"></span><span class="skel" style="width:60%"></span></li>`).join("");
  $("#lib-count").textContent = "";
  try { replay.list = await api(`/api/requests?set=${set}`); }
  catch (err) { $("#replay-list").innerHTML = `<li class="empty">${icon("alert")}Couldn't load this dataset: ${esc(err.message)}</li>`; return; }
  replay.status = {};
  renderReplayList();
  api(`/api/benchmark?set=${set}`).then((b) => {
    (b.rows || []).forEach((r) => (replay.status[r.id] = r));
    renderReplayList();
  }).catch(() => {});
  if (replay.list.length) openReplay(replay.list[0].id);
}

function renderReplayList() {
  const rows = replay.list.filter((r) =>
    (replay.tag === "all" || (replay.tag === "plain" ? !r.tags.length : r.tags.includes(replay.tag))) &&
    (!replay.q || r.text.toLowerCase().includes(replay.q) || r.id.includes(replay.q)));
  $("#lib-count").textContent = `${rows.length} of ${replay.list.length} requests`;
  $("#replay-list").innerHTML = rows.slice(0, 400).map((r) => {
    const st = replay.status[r.id];
    const mark = !st ? "" : st.wrong ? `<span class="chip bad">${icon("alert")}wrong commit</span>` : !st.correct ? `<span class="chip bad">${icon("x")}missed</span>`
      : st.early ? `<span class="chip warn">${plural(st.early, "word")} early</span>` : `<span class="chip">at the end</span>`;
    return `<li data-id="${r.id}" tabindex="0" class="${replay.current === r.id ? "on" : ""}" aria-current="${replay.current === r.id}"><span>${esc(r.text)}</span>
      <span class="meta">${r.tags.map((t) => `<span class="chip">${esc(TAGS[t] || t)}</span>`).join("")}<span class="e">${mark}</span></span></li>`;
  }).join("") || `<li class="empty">No requests match these filters.<button class="btn sm" type="button" data-clear>Clear filters</button></li>`;
}

async function openReplay(id) {
  replay.current = id;
  $$("#replay-list li").forEach((li) => { li.classList.toggle("on", li.dataset.id === id); li.setAttribute("aria-current", String(li.dataset.id === id)); });
  let run;
  try { run = await api("/api/trace", { set: replay.set, id }); } catch (err) { showStageError($("#replay-stage"), err); return; }
  const g = run.gold;
  $("#replay-head").innerHTML = `
    <div class="meta"><span class="chip">${esc(g.id)}</span>${g.tags.map((t) => `<span class="chip">${esc(TAGS[t] || t)}</span>`).join("")}
      <span>Target${tip("target")} <b>${esc(g.target)}${g.target_product ? " · " + esc(g.target_product.title) : ""}</b></span></div>`;
  replayStage.load(run, { animate: true, pace: Math.min(state.pace, 300) });
}

/* ================================================================================
   Ledger
   ================================================================================ */
let ledgerSet = "dev";

function initLedger() {
  const seg = $("#ledger-set");
  const names = { dev: "Dev set", stress: "Unseen wording I", stress2: "Unseen wording II" };
  seg.innerHTML = Object.keys(state.meta.datasets).map((k) => `<button type="button" role="radio" data-set="${k}" aria-checked="${k === "dev"}">${names[k] || k}</button>`).join("");
  seg.onclick = (e) => {
    const b = e.target.closest("button"); if (!b) return;
    $$("#ledger-set button").forEach((x) => x.setAttribute("aria-checked", String(x === b)));
    ledgerSet = b.dataset.set;
    renderLedger();
  };
}

async function renderLedger() {
  const el = $("#ledger");
  el.innerHTML = `<div class="ledger-skel" aria-label="Scoring with evaluate.py"><div class="skel a"></div><div class="skel b"></div></div>`;
  let b;
  try { b = await api(`/api/benchmark?set=${ledgerSet}`); }
  catch (err) {
    el.innerHTML = `<div class="panel error"><p>${icon("alert")} Couldn't score this dataset: ${esc(err.message)}</p><button class="btn sm" type="button" id="ledger-retry">${icon("refresh")}Try again</button></div>`;
    $("#ledger-retry").onclick = renderLedger;
    return;
  }
  const s = b.policies.eager, base = b.baseline;
  const ceiling = s.oracle_share != null ? 100 * (0.4 + 0.6 * s.oracle_share) : null;
  const scale = Math.ceil(Math.max(ceiling || 0, s.score, 50) / 10) * 10;
  const bound = s.commits ? (300 / s.commits) : null;
  const gain = base.score > 0 ? 100 * (s.score / base.score - 1) : null;
  const accDelta = 100 * (s.accuracy - base.accuracy);
  const tags = Object.entries(s.by_tag);
  const cmp = (cls, name, v, t) => `<div class="cmp ${cls}"><span class="n">${name}${t ? tip(t) : ""}</span><div class="trk"><span style="width:${(100 * v / scale).toFixed(1)}%"></span></div><span class="v">${v.toFixed(1)}</span></div>`;
  const POL = { tail: "Cautious", eager: "Anumaan", bold: "Bold" };
  const pos = { tail: 12, eager: 50, bold: 88 };

  el.innerHTML = `
    <section class="panel ledger-hero">
      <div class="score">
        <p class="label" style="margin:0"><span>Score${tip("score")}</span><span class="aside">${esc(b.label)}</span></p>
        <div class="big">${s.score.toFixed(1)}</div>
        <div class="row">${gain !== null ? `<span class="chip good">+${gain.toFixed(1)}% vs baseline</span>` : ""}<span class="chip">${b.n} requests</span></div>
      </div>
      <div class="compare">
        ${cmp("us", "Anumaan", s.score)}
        ${cmp("base", "Baseline", base.score)}
        ${ceiling ? cmp("best", "Best possible", ceiling, "best") : ""}
        <div class="cmp-axis"><span>0</span><span>${scale / 2}</span><span>${scale}</span></div>
      </div>
    </section>

    <section class="panel kpis">
      <div class="kpi good"><span class="k">Accuracy</span><span class="v">${pct(s.accuracy)}</span>
        <span class="d"><span class="chip good">+${accDelta.toFixed(1)} pts</span>baseline ${pct(base.accuracy)}</span></div>
      <div class="kpi ${s.wrong_commits ? "" : "good"}"><span class="k">Wrong commits${tip("wrong")}</span><span class="v" ${s.wrong_commits ? 'style="color:var(--clay)"' : ""}>${s.wrong_commits}${s.wrong_commits ? "" : icon("check", "ico")}</span>
        <span class="d">across ${s.commits} early commits</span></div>
      <div class="kpi"><span class="k">Earliness${tip("earliness")}</span><span class="v">${pct(s.early_share)}</span>
        ${s.oracle_share != null ? `<div class="pbar"><span style="width:${(100 * s.early_share / s.oracle_share).toFixed(1)}%"></span></div><span class="d">${(100 * s.early_share / s.oracle_share).toFixed(0)}% of the best possible ${pct(s.oracle_share)}</span>` : `<span class="d">of each request</span>`}</div>
      <div class="kpi"><span class="k">Searches per request${tip("searches")}</span><span class="v">${s.searches.toFixed(2)}</span>
        <span class="d">wasted ${s.wasted.toFixed(2)} · baseline ${base.searches.toFixed(2)}</span></div>
      <div class="kpi"><span class="k">Latency per word${tip("latency")}</span><span class="v">${s.latency_ms.toFixed(2)}<small>ms</small></span>
        <span class="d">p95 ${s.latency_p95_ms.toFixed(2)} ms · no model calls</span></div>
      <div class="kpi"><span class="k">Words saved${tip("saved")}</span><span class="v">${s.early_words.toFixed(2)}<small>words</small></span>
        <span class="d">per request, before the shopper finished</span></div>
    </section>

    <div class="two">
      <section class="panel sec">
        <p class="label">By kind of request</p>
        <div class="table-wrap"><table class="t"><thead><tr><th>Kind</th><th class="n">Requests</th><th class="n">Accuracy</th><th class="n">Wrong</th><th>Earliness${tip("earliness")}</th><th class="n">Score</th></tr></thead><tbody>
        ${tags.map(([k, t]) => `<tr><td>${esc(TAGS[k] || k)}</td><td class="n">${t.requests}</td>
          <td class="n ${t.accuracy >= 0.999 ? "ok" : "strong"}">${pct(t.accuracy)}</td><td class="n ${t.wrong_commits ? "" : "ok"}">${t.wrong_commits}</td>
          <td class="e"><div class="ebar">${t.oracle_share != null ? `<span class="orc" style="width:${Math.min(100, 100 * t.oracle_share / 0.3)}%"></span>` : ""}<span class="our" style="width:${Math.min(100, 100 * t.early_share / 0.3)}%"></span></div>
            <div class="ebar-l">${pct(t.early_share)}${t.oracle_share != null ? ` of ${pct(t.oracle_share)} possible` : ""}</div></td>
          <td class="n strong">${t.score.toFixed(1)}</td></tr>`).join("")}
        </tbody></table></div>
        <p class="note">Earliness bar: green is how early Anumaan committed; grey is the most each kind of request allowed.</p>
      </section>
      <section class="panel sec">
        <p class="label">The risk dial<span class="aside">when to commit</span></p>
        <div class="spectrum" role="img" aria-label="Commit policies from cautious to bold; Anumaan sits in the middle">
          <div class="rail"></div>
          ${["tail", "eager", "bold"].map((k) => `<div class="pt${k === "eager" ? " sel" : ""}" style="left:${pos[k]}%">${k === "eager" ? `<span class="flagl">selected</span>` : ""}<i></i><b>${POL[k]}</b></div>`).join("")}
        </div>
        <div class="spec-ends"><span>commits later, never wrong</span><span>commits sooner, sometimes wrong</span></div>
        <table class="pcmp"><thead><tr><th></th>${["tail", "eager", "bold"].map((k) => `<th class="${k === "eager" ? "sel" : ""}">${POL[k]}</th>`).join("")}</tr></thead><tbody>
          <tr><td>Score</td>${["tail", "eager", "bold"].map((k) => `<td class="${k === "eager" ? "sel" : ""}">${b.policies[k].score.toFixed(1)}</td>`).join("")}</tr>
          <tr><td>Wrong commits</td>${["tail", "eager", "bold"].map((k) => `<td class="${k === "eager" ? "sel" : b.policies[k].wrong_commits ? "bad" : ""}">${b.policies[k].wrong_commits}</td>`).join("")}</tr>
          <tr><td>Earliness</td>${["tail", "eager", "bold"].map((k) => `<td class="${k === "eager" ? "sel" : ""}">${pct(b.policies[k].early_share)}</td>`).join("")}</tr>
        </tbody></table>
        <p class="note">Bold commits as a new phrase opens. That buys a little earliness, but corrections land right after values, so it sometimes shows a wrong product. Anumaan keeps that at zero.${bound ? ` With 0 wrong in ${s.commits} commits, the true rate is below ${bound.toFixed(2)}% at 95% confidence.` : ""}</p>
      </section>
    </div>
    <section class="panel sec limits" id="limits"></section>`;
  renderLimits();
}

/* Search limit: the same agent, scored under each cap on wasted searches. */
async function renderLimits() {
  const el = $("#limits"); if (!el) return;
  const set = ledgerSet;
  el.innerHTML = `<p class="label">Search limit<span class="aside">how many extra searches it may spend</span></p><div class="skel" style="height:120px"></div>`;
  let d;
  try { d = await api(`/api/search-limits?set=${set}`); } catch (err) { el.innerHTML = `<p class="note">${icon("alert")} Couldn't score the limits: ${esc(err.message)}</p>`; return; }
  if (set !== ledgerSet || !$("#limits")) return;
  const cur = state.maxWasted;
  const k = (m) => (m === null ? "none" : String(m));
  el.innerHTML = `
    <p class="label"><span>Search limit${tip("limit")}</span><span class="aside">how many extra searches it may spend</span></p>
    <div class="limits-body">
      <div>
        <div class="seg" role="radiogroup" aria-label="Limit on extra searches">${d.limits.map((r) => `<button type="button" role="radio" data-lim="${k(r.limit)}" aria-checked="${r.limit === cur}">${limitLabel(r.limit)}</button>`).join("")}</div>
        <p class="note">The first search is free; each one after it is wasted and costs 0.02. Anumaan plans for one search and narrows later words inside that result, so it rarely needs a second. A second search only happens after a big correction (say, a different brand and product). Capping it saves the cost but can miss that correction. The limit you pick here also applies on Listen and Replay.</p>
      </div>
      <div class="table-wrap"><table class="t"><thead><tr><th>Extra searches</th><th class="n">Score</th><th class="n">Accuracy</th><th class="n">Searches / request</th><th class="n">Most in one request</th><th class="n">Wrong</th></tr></thead><tbody>
        ${d.limits.map((r) => `<tr class="${r.limit === cur ? "sel" : ""}" data-lim="${k(r.limit)}"><td>${limitLabel(r.limit)}</td><td class="n strong">${r.score.toFixed(1)}</td>
          <td class="n">${pct(r.accuracy)}</td><td class="n">${r.searches.toFixed(3)}</td><td class="n">${r.max_searches}</td><td class="n ${r.wrong_commits ? "" : "ok"}">${r.wrong_commits}</td></tr>`).join("")}
      </tbody></table></div>
    </div>`;
  el.onclick = (e) => {
    const b = e.target.closest("[data-lim]"); if (!b) return;
    setSearchLimit(b.dataset.lim === "none" ? null : +b.dataset.lim);
  };
}

/* ================================================================================
   Shell
   ================================================================================ */
function setView(v) {
  $$(".tabs button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.view === v)));
  $$(".view").forEach((s) => s.classList.toggle("on", s.id === "view-" + v));
  if (v === "ledger") renderLedger();
  history.replaceState(null, "", location.search + "#" + v);
}

async function main() {
  state.meta = await api("/api/meta");
  $("#status").innerHTML = `<span><span class="dot"></span>${state.meta.catalogue_size.toLocaleString("en-IN")} products</span>
    <span>no model calls · under 1 ms a word</span>`;
  $("#foot-note").textContent = "Every lookup is a counted search. The agent never sees the answers.";
  $$(".tabs button").forEach((b) => (b.onclick = () => setView(b.dataset.view)));
  $("#theme").onclick = () => {
    const root = document.documentElement;
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem("anumaan-theme", root.dataset.theme); } catch (e) { /* not saved */ }
  };
  initListen();
  initVoice();
  initLedger();
  const start = location.hash.slice(1);
  if (["listen", "replay", "ledger"].includes(start)) setView(start);
  await initReplay();
  document.addEventListener("keydown", (e) => {
    if (e.target.matches("input, select, textarea, button, [role=slider], li[data-id]")) return;
    const stage = $("#view-replay").classList.contains("on") ? replayStage : listenStage;
    if (!stage.run || $("#view-ledger").classList.contains("on")) return;
    if (e.key === "ArrowRight") { stage.stop(); stage.show(stage.step + 1); }
    if (e.key === "ArrowLeft") { stage.stop(); stage.show(stage.step - 1); }
    if (e.key === " ") { e.preventDefault(); stage.control("toggle"); }
  });
}

main().catch((err) => {
  $("main").insertAdjacentHTML("afterbegin", `<div class="panel error" style="margin-bottom:24px"><p>Could not reach the console server: ${esc(err.message)}</p>
    <button class="btn sm" type="button" onclick="location.reload()">Try again</button></div>`);
});
