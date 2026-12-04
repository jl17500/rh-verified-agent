// One Skill Away — page logic. Everything shown comes from the server, which replays cached data.
// A reload always starts from the beginning: nothing here is stored.
// Display rule: each beat shows one headline; anything else sits behind a click.
(() => {
  const data = JSON.parse(document.getElementById("page-data").textContent);
  const STEPS = ["Test the gap", "Close the gap", "Certify"];
  const CAPTION_MS = 1200;
  const STAGGER_MS = 333;   // ending: badge, then the count, then Filled
  const ANSWER_MIN = 18;    // demo: how long her saved answer took
  const state = {
    on: false,           // "One skill away" toggle
    selected: null,      // candidate id in the right panel
    stage: "idle",       // idle | profile | sample | later | certified
    graded: false,
    courseCompleted: false,
    certified: null,     // certify response
    sent: {},            // candidate id -> work sample sent (this page only; nothing is stored)
    firstRecord: {},     // candidate id -> their graded sample, shown after "skip ahead two weeks"
    fetched: {},         // url -> json
  };

  const $ = (sel, root = document) => root.querySelector(sel);
  const esc = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[ch]);
  const plural = (n, one, many) => `${n} ${n === 1 ? one : many || one + "s"}`;
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const get = async (url) => (state.fetched[url] ??= await (await fetch(url)).json());
  const short = (kind) => String(kind).replace(/ mismatch$/, "");

  // ---------- Icons ----------
  const ICON = {
    check: (s = 18) =>
      `<svg viewBox="0 0 20 20" width="${s}" height="${s}" aria-hidden="true"><circle cx="10" cy="10" r="9.5" fill="#DDEFE5"/><path d="M6 10.4l2.6 2.6L14 7.4" fill="none" stroke="#1F7A57" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    solid: (s = 22) =>
      `<svg viewBox="0 0 20 20" width="${s}" height="${s}" aria-hidden="true"><circle cx="10" cy="10" r="10" fill="#1F7A57"/><path d="M6 10.4l2.6 2.6L14 7.4" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    tick: (s = 14) =>
      `<svg viewBox="0 0 20 20" width="${s}" height="${s}" aria-hidden="true"><path d="M4.5 10.5l3.6 3.6L15.5 6.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    warn: (s = 16) =>
      `<svg viewBox="0 0 20 20" width="${s}" height="${s}" aria-hidden="true"><path d="M10 1.8L19 17.5H1z" fill="#B2402A" stroke="#B2402A" stroke-width="1.2" stroke-linejoin="round"/><path d="M10 7.5v4.6" stroke="#fff" stroke-width="1.9" stroke-linecap="round"/><circle cx="10" cy="14.6" r="1.1" fill="#fff"/></svg>`,
    seal:
      '<svg viewBox="0 0 40 40" width="44" height="44" aria-hidden="true"><circle cx="20" cy="20" r="18" fill="#1F7A57"/><circle cx="20" cy="20" r="14.5" fill="none" stroke="#FFFFFF" stroke-opacity=".45" stroke-width="1"/><path d="M13.5 20.5l4.5 4.5 8.5-9.5" fill="none" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  };

  const byId = (id) =>
    [...data.one_skill_away, ...data.not_proven, ...data.new_to_rh].find((c) => c.candidate_id === id);

  // ---------- The order ----------
  function renderOrder() {
    const o = data.order;
    $("#job-title").textContent = o.title;
    $("#order-facts").textContent = `${parseInt(o.terms, 10)}-month contract · ${o.location} · ${o.rate} bill rate`;
    renderMust();
    renderStatus();
  }

  // With a one-skill-away contractor selected: "5 of 6", a tick on each skill she has, the gap dashed.
  // Certified: the gap turns green.
  function renderMust() {
    const o = data.order;
    const c = state.selected && data.one_skill_away.find((x) => x.candidate_id === state.selected);
    const done = c && isCertified(c);
    const has = (s) => c && (done || !c.missing.includes(s));
    const count = `<li class="count">Must know${c ? ` <b>${done ? o.must_know.length : c.has} of ${o.must_know.length}</b>` : ""}</li>`;
    $("#must").innerHTML = count + o.must_know
      .map((s) => {
        const note = o.skill_notes?.[s];
        const cls = [note ? "new" : "", !c ? "" : !has(s) ? "gap" : done && c.missing.includes(s) ? "has closed" : "has"].join(" ").trim();
        return `<li${cls ? ` class="${cls}"` : ""} title="${esc(note || "")}">${has(s) ? ICON.check(16) : ""}${esc(s)}</li>`;
      })
      .join("");
  }

  function renderStatus() {
    const filled = Boolean(state.certified);
    $("#status").dataset.state = filled ? "filled" : "risk";
    $("#status-text").textContent = `${money(data.order_value)} order filled`;
    $("#status-text").hidden = !filled;
  }

  // ---------- Left column ----------
  const pct = (x) => `${Math.round(x * 100)}%`;
  const money = (v) => `$${Math.round(v / 1000)}K`;
  const isCertified = (c) => state.certified?.candidate_id === c.candidate_id;

  // Two model outputs side by side, each with its own label from the model and the reason
  // behind it, all from the data (sample data).
  function predsHTML(c) {
    const r = c.readiness, f = c.completion, ev = c.evidence;
    const cell = (p, label, what, why, tip = "") => `<div class="pred">
        <div class="pred-num"><b>${pct(p)}</b> ${esc(label.toLowerCase())}</div>
        <div class="pred-what">${what}</div><div class="pred-why"${tip ? ` title="${tip}"` : ""}>${esc(why)}</div></div>`;
    return `<div class="preds">${cell(r.p, r.label, "Rated 4+ after the course", `${ev.rated_4_plus} of ${ev.total} like her did`,
        "Contractors with her rating and a related skill, rated 4.0+ after learning a new one")}${cell(f.p, f.label, "Will finish the contract", f.reason)}</div>
      <p class="fine">Sample data · scored without name, age or address</p>`;
  }

  // Chips for labels and statuses. Grey = fact, amber = open item, green = passed.
  const chip = (text, tone = "") => `<span class="chip ${tone}">${text}</span>`;

  // The missing skill, how many open orders it holds up, and how many did six months ago
  // (both counted from data/open_orders.csv). No forecast.
  function trend(t) {
    if (!t) return "";
    const then = t.open_six_months_ago, month = t.six_months_ago;
    return then < t.open_now ? `up from ${then} in ${month}`
      : then > t.open_now ? `down from ${then} in ${month}` : `same as in ${month}`;
  }

  function missingChip(c) {
    const d = c.demand;
    const t = trend(c.trend);
    return chip(`${esc(c.missing[0])}${d ? ` · <b class="nw">blocks ${d.open_orders} orders</b>${t ? ` · <span class="nw">${t}</span>` : ""}` : ""}`, "amber dashed");
  }

  function osaCard(c) {
    const done = isCertified(c);  // certified: the gap is closed
    const skills = done
      ? `<b>${c.summary.avg_rating}★</b>${chip(`${c.of} of ${c.of} skills`)}${chip(esc(c.missing[0]), "green pop")}`
      : `<b>${c.summary.avg_rating}★</b>${chip(`${c.has} of ${c.of} skills`)}${missingChip(c)}`;
    return `
      <li class="card osa" data-id="${c.candidate_id}" tabindex="0" role="button" aria-label="Open ${esc(c.name)}">
        <div class="card-head"><div class="name">${esc(c.name)}</div>${done ? chip("Certified", "green pop") : ""}</div>
        <div class="gap-line">${skills}</div>
        ${predsHTML(c)}
      </li>`;
  }

  function quietCard(c, line) {
    return `<li class="card quiet"><span class="name">${esc(c.name)}</span><span class="chips">${line}</span></li>`;
  }

  // New to Robert Half: what we know, and the one thing to do next. Sending is shown on this page only.
  function newCard(c) {
    const sent = state.sent[c.candidate_id];
    const action = c.path !== "work_sample" ? ""
      : sent ? `<span class="side-tab done" role="status"><span class="v">Sent</span></span>`
      : `<button class="side-tab send" data-id="${c.candidate_id}" aria-label="Send work sample">
           <span class="v" aria-hidden="true">Send sample</span><span class="h" aria-hidden="true">Send work sample <span>→</span></span></button>`;
    const first = state.firstRecord[c.candidate_id];  // after "skip ahead two weeks"
    const placed = chip(c.summary ? plural(c.summary.placements, "placement") : "Never placed");
    const resume = chip(`${c.has} of ${c.of} on résumé`);
    const chips = !first
      ? chip("In database") + placed + resume + chip(sent ? "Sample sent" : "Not yet tested", "amber")
      : placed + resume + (first.first_record
        ? chip(`First record: work sample ${first.result.score} of ${first.result.out_of}`, "green pop")
        : chip(`Work sample ${first.result.score} of ${first.result.out_of}`, "amber pop"));
    return `<li class="card quiet new"><span class="name">${esc(c.name)}</span>${action}<span class="chips row">${chips}</span></li>`;
  }

  function renderLeft() {
    const n = data.proven.length + (state.certified ? 1 : 0);
    $("#proven-count").textContent = n;
    $("#proven-label").textContent = n === 1 ? "proven match" : "proven matches";
    renderMust();
    $("#osa-list").innerHTML = state.on ? data.one_skill_away.map(osaCard).join("") : "";
    $("#not-proven").innerHTML = data.not_proven
      .map((c) => quietCard(c, c.summary
        ? `<b>${c.summary.avg_rating}★</b>${chip(plural(c.summary.early_exits, "early exit"))}${c.completion
            ? `<span title="${esc(c.completion.reason)}">${chip(`Will finish: ${esc(c.completion.label)}`, c.completion.label === "Likely" ? "green" : "amber")}</span>` : ""}`
        : chip(esc(c.reason))))
      .join("");
    $("#new-rh").innerHTML = data.new_to_rh.map(newCard).join("");
    document.querySelectorAll(".send").forEach((b) =>
      b.addEventListener("click", () => { state.sent[b.dataset.id] = true; renderLeft(); }));
    document.querySelectorAll(".card.osa").forEach((el) => {
      el.addEventListener("click", () => select(el.dataset.id));
      el.addEventListener("keydown", (e) => {
        if (e.target === el && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); select(el.dataset.id); }
      });
    });
  }

  // ---------- Right panel ----------
  function stepsHTML() {
    const at = { profile: 0, sample: 0, later: 2, certified: 3 }[state.stage] ?? 0;
    const done = (i) => i < at || (i === 0 && state.graded) || (i === 1 && state.courseCompleted);
    return `<ol class="steps">${STEPS.map((s, i) =>
      `<li class="${done(i) ? "done" : i === at ? "now" : ""}">${done(i) ? ICON.check(22) : `<span class="step-num">${i + 1}</span>`}${s}</li>`).join("")}</ol>`;
  }

  // The steps run across the top of the panel; her name sits under them, with an optional note on the right.
  function head(c, aside = "") {
    return `${stepsHTML()}<div class="p-head"><div class="p-name">${esc(c.name)}</div>${aside}</div>`;
  }

  // The gap as a tile with the one action, beside what the test is.
  function profileHTML(c, task) {
    const n = c.demand?.open_orders;
    return `${head(c)}
      <div class="tile-row">
        <div class="hero-tile">
          <p class="tile-kicker">Missing skill</p>
          <h2 class="tile-title">${esc(c.missing[0])}</h2>
          <p class="tile-sub">${c.course.weeks}-week course</p>
          <div class="tile-foot">
            ${n ? `<div class="tile-stat"><b>${n}</b><span>open orders blocked</span></div>` : "<span></span>"}
            <button class="btn" id="test-gap">Test the gap</button>
          </div>
        </div>
        <div class="side-tile">
          <p class="tile-kicker">Work sample</p>
          <h3 class="tile-title">Find what the AI matched wrong</h3>
          <div class="tile-foot"><div class="tile-stat"><b>${task.rows.length}</b><span>AI-matched lines</span></div></div>
        </div>
      </div>`;
  }

  // Entry shows both sides of the match, so every planted error stays visible in 4 columns.
  const COLS = [["line", "#"], ["description", "Description"], ["gl_amount", "Amount"], ["matched_amount", "AI match"]];
  const num = (s) => Number(String(s).replace(/,/g, ""));

  // What was wrong with a flagged row, in a few words, read from the row itself.
  function why(kind, r) {
    if (/amount/.test(kind)) return `Off by $${Math.abs(num(r.gl_amount) - num(r.matched_amount)).toLocaleString("en-US")}`;
    if (/duplicate/.test(kind)) return "Duplicate invoice";
    if (/vendor/.test(kind)) return "Wrong vendor";
    if (/intercompany/.test(kind)) return `${r.gl_currency} matched to ${r.matched_currency}`;
    return short(kind);
  }

  function tableHTML(task, marks) {
    const byLine = Object.fromEntries((marks || []).map((m) => [m.line, m]));
    const cls = { line: "line", gl_amount: "num", matched_amount: "num", description: "desc" };
    const rows = task.rows.map((r) => {
      const m = byLine[r.line];
      const mark = !m ? "" : m.status === "found"
        ? `<span class="pill found" title="Found">${ICON.tick(15)}${esc(why(m.kind, r))}</span>`
        : `<span class="pill missed" title="Missed">${ICON.warn(15)}Missed: ${esc(why(m.kind, r))}</span>`;
      // In a flagged row, the AI's value that differs from the ledger is marked.
      const diffAmt = m && num(r.gl_amount) !== num(r.matched_amount);
      const diffCur = m && r.gl_currency !== r.matched_currency;
      const cell = (k) => {
        if (k === "line") return esc(r.line);
        if (k === "matched_amount") {
          const amt = esc(String(r[k]).replace(/\.00$/, ""));
          return `${diffAmt ? `<span class="diff">${amt}</span>` : amt} <span class="cur${diffCur ? " diff" : ""}">${esc(r.matched_currency)}</span>`;
        }
        const cur = { gl_amount: r.gl_currency, matched_amount: r.matched_currency }[k];
        // whole-dollar amounts drop the .00 so every row stays on one line
        return cur ? `${esc(String(r[k]).replace(/\.00$/, ""))} <span class="cur">${esc(cur)}</span>` : esc(r[k]);
      };
      return `<tr class="${m ? m.status : ""}" title="${esc(r.gl_entry)} → ${esc(r.matched_to)}">${COLS.map(([k]) => `<td class="${cls[k]}">${cell(k)}</td>`).join("")}<td class="mark">${mark}</td></tr>`;
    }).join("");
    return `<div class="table-wrap"><table>
      <thead><tr>${COLS.map(([k, h]) => `<th class="${cls[k] === "num" ? "num" : ""}">${h}</th>`).join("")}<th>Status</th></tr></thead>
      <tbody>${rows}</tbody></table></div>`;
  }

  function sampleHTML(c, task, grade) {
    const result = grade && state.graded ? grade.result : null;
    const missed = result?.missed?.[0];
    const course = c.course;
    return `${head(c, `<div class="sent">Sent to ${esc(c.name.split(" ")[0])} · completed in ${ANSWER_MIN} min</div>`)}
      ${tableHTML(task, result ? grade.marks : null)}
      ${result
        ? `<div class="result">
             <div class="result-num">${result.score} of ${result.out_of}</div>
             <div class="result-line">${missed ? `Missed the ${esc(short(missed.kind))} error. Week ${missed.week} covers it.` : "Found every error."}</div>
             <details class="answer"><summary>Show answer</summary><p>${esc(grade.answer)}</p></details>
           </div>
           <div class="course">
             <div><div class="course-title">${esc(course.course)}</div>
               <div class="course-meta">${course.weeks} weeks · $${course.cost_usd} · paid by Robert Half</div></div>
             <button class="btn ghost" id="skip">Demo: skip ahead two weeks</button>
           </div>`
        : `<p class="grading">Grading…</p>`}`;
  }

  function laterHTML(c, grade, retest) {
    const r = grade.result;
    const missed = r.missed?.[0];
    const certified = state.certified;
    return `${head(c)}
      <div class="ticks">
        <div class="tick">${ICON.solid()}<span><span class="tick-title">Work sample</span>
          <span class="tick-sub">Scored ${r.score} of ${r.out_of}</span></span></div>
        <div class="tick second">${ICON.solid()}<span><span class="tick-title">Course</span>
          <span class="tick-sub">Finished the ${c.course.weeks}-week course</span></span></div>
        <div class="tick third">${ICON.solid()}<span><span class="tick-title">Live retest with recruiter</span>
          <span class="tick-sub">Passed${missed ? `: caught the ${esc(short(missed.kind))} error she missed` : ""}</span></span></div>
      </div>
      <div class="actions">${certified
        ? `<div class="badge">${ICON.seal}<div><div class="badge-title">${esc(certified.badge)}</div>
             <div class="badge-sub">${esc(c.name)} · ${esc(c.course.skill)} · ${new Date(`${data.skip_ahead_to}T00:00:00`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}</div></div></div>`
        : `<button class="btn" id="certify">Certify</button><span class="hint" id="certify-note"></span>`}</div>
      ${certified && c.demand ? demandHTML(c.demand) : ""}
      <details class="retest"><summary>Show live retest</summary>${tableHTML(retest.task, retest.marks)}</details>`;
  }

  // After she is certified, she no longer counts: one order filled, one fewer contractor one course away.
  function demandHTML(d) {
    const tile = (n, label) => `<div class="tile"><div class="tile-num">${n}</div><div class="tile-label">${label}</div></div>`;
    return `<div class="tiles">${tile(d.open_orders - 1, "more open orders need this skill")}${tile(d.one_course_away - 1, "contractors one course away")}</div>`;
  }

  // Opening frame: what the order is worth and why it is stuck. The value comes from the server
  // (bill rate x 40 h x 52 / 12 x months).
  function stakesHTML() {
    const o = data.order;
    return `<div class="stakes">
        <p class="stakes-head">No proven contractor has all ${o.must_know.length} skills</p>
        <div class="stakes-nums">
          <div><b>${money(data.order_value)}</b><span>order value</span></div>
        </div>
      </div>`;
  }

  async function renderPanel() {
    const panel = $("#panel");
    const c = state.selected && byId(state.selected);
    if (!c || state.stage === "idle") {
      panel.className = state.on ? "panel empty" : "panel empty stakes-panel";
      panel.innerHTML = state.on ? "<p>Select a contractor.</p>" : stakesHTML();
      return;
    }
    panel.className = "panel";
    if (state.stage === "profile") {
      panel.innerHTML = profileHTML(c, await get(`/worksample/${c.candidate_id}`));
      $("#test-gap").addEventListener("click", testGap);
    } else if (state.stage === "sample") {
      const [task, grade] = await Promise.all([get(`/worksample/${c.candidate_id}`), get(`/grade/${c.candidate_id}`)]);
      panel.innerHTML = sampleHTML(c, task, grade);
      $("#skip")?.addEventListener("click", skipAhead);
    } else {
      const [grade, retest] = await Promise.all([get(`/grade/${c.candidate_id}`), get(`/retest/${c.candidate_id}`)]);
      panel.innerHTML = laterHTML(c, grade, retest);
      $("#certify")?.addEventListener("click", certify);
    }
  }

  // ---------- Beats ----------
  function setToggle(on) {
    state.on = on;
    $("#osa-toggle").setAttribute("aria-checked", String(on));
    if (on && data.one_skill_away.length) {
      state.selected = data.one_skill_away[0].candidate_id;
      state.stage = "profile";
    } else {
      Object.assign(state, { selected: null, stage: "idle", graded: false, courseCompleted: false, certified: null, firstRecord: {} });
    }
    renderStatus();
    renderLeft();
    renderPanel();
  }

  function select(id) {
    if (state.selected === id) return;
    Object.assign(state, { selected: id, stage: "profile", graded: false, courseCompleted: false, certified: null, firstRecord: {} });
    renderStatus();
    renderLeft();
    renderPanel();
  }

  async function testGap() {
    state.stage = "sample";
    await renderPanel();
    await wait(1200);
    state.graded = true;
    renderPanel();
  }

  async function skipAhead() {
    const c = byId(state.selected);
    await Promise.all([get(`/grade/${c.candidate_id}`), get(`/retest/${c.candidate_id}`)]);  // ready behind the caption
    const caption = $("#caption");
    caption.hidden = false;
    await wait(CAPTION_MS);         // "Two weeks later", full width, before the second tick
    caption.hidden = true;
    state.courseCompleted = true;   // demo control: the course is done two weeks later
    state.stage = "later";
    // Anyone new to Robert Half whose sample was sent has their graded result two weeks later.
    for (const n of data.new_to_rh.filter((n) => state.sent[n.candidate_id])) {
      state.firstRecord[n.candidate_id] = await get(`/first-record/${n.candidate_id}`);
    }
    renderPanel();
    renderLeft();
  }

  async function certify() {
    const btn = $("#certify");
    btn.disabled = true;
    const res = await fetch(`/certify/${state.selected}`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ course_completed: state.courseCompleted }),
    });
    const body = await res.json();
    if (!res.ok) {
      $("#certify-note").textContent = body.reason;
      btn.disabled = false;
      return;
    }
    state.certified = body;
    state.stage = "certified";
    await renderPanel();      // the badge
    await wait(STAGGER_MS);
    renderLeft();             // the count goes to 1, her pill, the sixth chip
    await wait(STAGGER_MS);
    renderStatus();           // Filled, last
  }

  $("#osa-toggle").addEventListener("click", () => setToggle(!state.on));
  renderOrder();
  renderLeft();
  renderPanel();
})();
