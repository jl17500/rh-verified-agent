// One Skill Away — page logic. Everything shown comes from the server, which replays cached data.
// A reload always starts from the beginning: nothing here is stored.
// Layout: full-width bands stacked top to bottom: the order, the candidates, then one detail band.
(() => {
  const data = JSON.parse(document.getElementById("page-data").textContent);
  const STEPS = ["Test the gap", "Close the gap", "Certify"];
  const CAPTION_MS = 1200;
  const STAGGER_MS = 333;   // ending: badge, then the count, then the order filled
  const ANSWER_MIN = 18;    // demo: how long her saved answer took
  const STEP_MS = 650;      // each step of the analysis (~3 s in all)
  const state = {
    ran: false,          // "Find who's one skill short" was clicked: the model has run
    analyzing: false,    // the analysis plays in the detail band
    candsOpen: false,    // during the later beats the candidates fold to one line; this opens them
    resumeOf: null,      // candidate id whose submitted résumé is open on its own
    peek: null,          // someone other than Danielle, open in the detail band beside her flow
    look: "back",        // the open tab for a person: back | forward | ahead | resume
    selected: null,      // the one-skill-away candidate whose flow is running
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
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const get = async (url) => (state.fetched[url] ??= await (await fetch(url)).json());
  const short = (kind) => String(kind).replace(/ mismatch$/, "");
  const pct = (x) => `${Math.round(x * 100)}%`;
  const money = (v) => `$${Math.round(v / 1000)}K`;
  const people = () => [...data.one_skill_away, ...data.not_proven, ...data.new_to_rh];
  const byId = (id) => people().find((c) => c.candidate_id === id);
  const resumeFor = (id) => data.resumes.find((r) => r.candidate_id === id);
  const firstName = (c) => c.name.split(" ")[0];
  const isCertified = (c) => state.certified?.candidate_id === c.candidate_id;
  const inFlow = () => ["sample", "later", "certified"].includes(state.stage) && !state.peek && !state.resumeOf;

  // Chips for labels and statuses. Grey = fact, amber = open item, green = passed.
  const chip = (text, tone = "") => `<span class="chip ${tone}">${text}</span>`;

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

  // ---------- The order ----------
  function renderOrder() {
    const o = data.order;
    $("#job-title").textContent = o.title;
    $("#order-facts").textContent = `${parseInt(o.terms, 10)}-month contract · ${o.location} · ${o.rate} bill rate`;
    renderMust();
    renderCount();
    renderStatus();
  }

  // With a one-skill-away contractor open: "5 of 6", a tick on each skill she has, the gap dashed.
  // Certified: the gap turns green.
  function renderMust() {
    const o = data.order;
    const c = state.selected && !state.peek && data.one_skill_away.find((x) => x.candidate_id === state.selected);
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

  // The count beside the title, then (last, when she is certified) what the order is worth.
  function renderCount() {
    const n = data.proven.length + (state.certified ? 1 : 0);
    $("#proven-count").textContent = n;
    $("#proven-label").textContent = n === 1 ? "proven match" : "proven matches";
  }

  function renderStatus() {
    const filled = Boolean(state.certified);
    $("#status").dataset.state = filled ? "filled" : "risk";
    $("#status-text").textContent = `· ${money(data.order_value)} order filled`;
    $("#status-text").hidden = !filled;
  }

  // ---------- The candidates: one row each, the same facts for everyone ----------
  function verdict(c) {
    if (isCertified(c)) return chip("Certified", "green pop");
    if (data.one_skill_away.includes(c)) return chip("One skill away", "amber");
    if (data.not_proven.includes(c)) return chip("Not a proven match");
    const first = state.firstRecord[c.candidate_id];
    if (first) return chip(`First record: ${first.result.score} of ${first.result.out_of}`, first.first_record ? "green pop" : "amber");
    return state.sent[c.candidate_id] ? chip("Sample sent", "amber") : chip("New to Robert Half");
  }

  const cell = (k, v, cls = "c-num") => `<span class="${cls}" data-k="${k}">${v}</span>`;
  const nameCell = (name, title, years) =>
    `<span class="c-name"><b>${esc(name)}</b><span>${esc(title)} · ${years} years</span></span>`;

  // Before matching (and while it runs): every résumé, each one click from the document.
  function resumesHTML() {
    const n = data.proven.length;
    return `<div class="band-head"><h2>Résumés <span class="count-pill">${data.resumes.length}</span></h2>
        <p class="band-line">Every résumé looks qualified, but matching finds <b>${n} proven contractor${n === 1 ? "" : "s"}</b>.</p></div>
      <div class="ctable pre" role="table" aria-label="Résumés">
        <div class="crow head" role="row"><span>Candidate</span><span>On the résumé</span><span>${state.analyzing ? "Status" : ""}</span><span></span></div>
        ${data.resumes.map((r) => `
        <button class="crow${state.resumeOf === r.candidate_id ? " on" : ""}" data-resume="${r.candidate_id}" role="row">
          ${nameCell(r.name, r.title, r.years_experience)}
          ${cell("On the résumé", chip(`${r.skills.length} of ${r.of} must-know skills`), "c-chip")}
          <span class="c-status" id="st-${r.candidate_id}">${state.analyzing ? "Queued" : ""}</span>
          <span class="c-go">${state.analyzing ? "" : "Résumé ›"}</span></button>`).join("")}
      </div>`;
  }

  // After matching: the same three people, now with what the record shows.
  function compareHTML() {
    const on = state.peek || (state.resumeOf ? null : state.selected);
    return `<div class="band-head"><h2>Candidates <span class="count-pill">${people().length}</span></h2>
        <p class="band-key">Rating and Finished: placement records · Skills: must-know skills on the résumé · Will finish: completion model</p>
        ${inFlow() || state.candsOpen ? `<button class="link" data-cands>Hide</button>` : ""}</div>
      <div class="ctable" role="table" aria-label="Candidates">
        <div class="crow head" role="row"><span>Candidate</span><span>Verdict</span><span>Rating</span><span>Finished</span><span>Skills</span><span>Will finish</span></div>
        ${people().map((c) => {
          const s = c.summary, r = resumeFor(c.candidate_id);
          return `
        <button class="crow${on === c.candidate_id ? " on" : ""}" data-person="${c.candidate_id}" role="row">
          ${nameCell(c.name, r.title, r.years_experience)}
          <span class="c-chip">${verdict(c)}</span>
          ${cell("Rating", s ? `${s.avg_rating}★` : "–")}
          ${cell("Finished", s ? `${s.placements - s.early_exits} of ${s.placements}` : "None yet")}
          ${cell("Skills", `${isCertified(c) ? c.of : c.has} of ${c.of}`)}
          ${cell("Will finish", c.completion ? pct(c.completion.p) : "–")}</button>`;
        }).join("")}
      </div>`;
  }

  // During the later beats the candidates fold to one line, so the work sample has the room.
  function foldedHTML() {
    return `<div class="cands-line"><h2>Candidates</h2>
        ${people().map((c) => `<button class="c-pick" data-person="${c.candidate_id}">${esc(c.name)}${verdict(c)}</button>`).join("")}
        <button class="link" data-cands>Show all</button></div>`;
  }

  function renderCands() {
    const band = $("#cands");
    const folded = state.ran && !state.analyzing && inFlow() && !state.candsOpen;
    band.className = `band cands${folded ? " folded" : ""}`;
    band.innerHTML = !state.ran || state.analyzing ? resumesHTML() : folded ? foldedHTML() : compareHTML();
    band.querySelectorAll("[data-person]").forEach((b) => b.addEventListener("click", () => choose(b.dataset.person)));
    band.querySelectorAll("[data-resume]").forEach((b) => b.addEventListener("click", () => openResume(b.dataset.resume)));
    band.querySelectorAll("[data-cands]").forEach((b) => b.addEventListener("click", () => {
      state.candsOpen = !state.candsOpen;
      renderCands();
    }));
    renderMust();
  }

  // Danielle (one skill away) opens her flow where it stands; anyone else opens beside it,
  // without resetting her progress.
  function choose(id) {
    Object.assign(state, { resumeOf: null, look: "back" });
    if (data.one_skill_away.some((c) => c.candidate_id === id)) {
      state.peek = null;
      if (state.selected !== id) { select(id); return; }
      state.candsOpen = false;
    } else {
      state.peek = id;
    }
    renderCands();
    renderPanel();
  }

  // ---------- The detail band ----------
  // Opening frame: what is stuck and what it is worth, then the one action that runs the model.
  // The value comes from the server (bill rate x 40 h x 52 / 12 x months).
  function stakesHTML() {
    const o = data.order;
    return `<div class="stakes">
        <p class="stakes-head">No proven contractor has all ${o.must_know.length} skills</p>
        <p class="stakes-num"><b>${money(data.order_value)}</b><span>order value, waiting</span></p>
        <div class="stakes-act"><button class="btn big" id="run">Find who's one skill short</button>
          <p class="hint">Checks Robert Half placement records, then predicts who can learn the missing skill.</p></div>
      </div>`;
  }

  // A person: verdict first, then one question per tab.
  const LOOKS = [
    ["back", "Looks back", "Record"],
    ["forward", "Looks forward", "Success"],
    ["ahead", "Looks ahead", "Next step"],
    ["resume", "Résumé", "As submitted"],
  ];

  function verdictLine(c) {
    if (data.one_skill_away.includes(c)) return `Strong record, one skill short: ${esc(c.missing[0])}`;
    if (data.not_proven.includes(c)) return esc(c.reason);
    const first = state.firstRecord[c.candidate_id];
    if (first) return first.first_record ? "First record entry from the work sample. Needs a first placement." : "Work sample not passed yet.";
    return "No Robert Half record yet. A work sample starts one.";
  }

  function personHTML(c, rec, task) {
    const tabs = data.one_skill_away.includes(c) ? LOOKS : LOOKS.filter(([k]) => k === "back" || k === "resume");
    const look = tabs.some(([k]) => k === state.look) ? state.look : "back";
    const body = look === "forward" ? forwardHTML(c)
      : look === "ahead" ? aheadHTML(c, task)
      : look === "resume" ? docHTML(resumeFor(c.candidate_id))
      : backHTML(c, rec);
    return `<div class="p-top"><div><div class="p-name">${esc(c.name)}</div>
          <p class="p-verdict">${verdict(c)}<span>${verdictLine(c)}</span></p></div>
        <div class="look-tabs" role="tablist" style="--n:${tabs.length}">${tabs.map(([k, t, sub]) =>
          `<button role="tab" data-look="${k}" aria-selected="${k === look}"><b>${t}</b><span>${sub}</span></button>`).join("")}</div></div>
      <div class="look-body">${body}</div>`;
  }

  // Looks back: the record in one line, then each placement.
  function outcome(r) {
    if (r.ended_early) return `Left at month ${r.months_worked} of ${r.contract_months}`;
    if (r.extended) return `Finished, extended to ${r.months_worked} months`;
    return "Finished";
  }

  function backHTML(c, rec) {
    const q = `<h2 class="q">Has ${esc(firstName(c))} done this work?</h2>`;
    if (!c.summary) {
      const first = state.firstRecord[c.candidate_id], sent = state.sent[c.candidate_id];
      const action = first
        ? chip(`First record: work sample ${first.result.score} of ${first.result.out_of}`, first.first_record ? "green pop" : "amber pop")
        : sent ? `${chip("Work sample sent", "amber")}<span class="hint">Graded result in two weeks</span>`
        : c.path === "work_sample" ? `<button class="btn" id="send-sample">Send work sample</button><span class="hint">A pass becomes the first record entry.</span>` : "";
      const note = first ? `The work sample scored ${first.result.score} of ${first.result.out_of}${first.first_record ? ", so it is the first record entry" : ""}.`
        : `The résumé names ${c.has} of ${c.of} must-know skills, but none has been tested.`;
      return `${q}<p class="look-note">${esc(firstName(c))} has no Robert Half placements yet. ${note}</p><div class="actions">${action}</div>`;
    }
    const s = c.summary;
    const n = (v, one, many) => `<b>${v}</b> ${v === 1 ? one : many}`;
    return `${q}
      <p class="look-sum"><b>${s.placements - s.early_exits} of ${s.placements}</b> contracts finished · <b>${s.avg_rating}★</b> average client rating ·
        ${n(s.extensions, "extension", "extensions")} · ${n(s.rehire_requests, "rehire request", "rehire requests")}</p>
      <div class="table-wrap"><table class="rec">
        <thead><tr><th>Year</th><th>Client</th><th>Role</th><th>Outcome</th><th class="num">Rating</th></tr></thead>
        <tbody>${rec.work_record.rows.map((r) => `<tr class="${r.ended_early ? "early" : ""}"><td class="line">${r.start_year}</td>
          <td>${esc(r.client)}</td><td>${esc(r.role)}</td><td>${outcome(r)}</td><td class="num">${r.client_rating}</td></tr>`).join("")}</tbody>
      </table></div>`;
  }

  // Looks forward: each model output as a bar, with a line at the average for similar contractors.
  function meter(what, p, label, good, total) {
    const her = Math.round(p * 100), avg = Math.round((good / total) * 100), diff = her - avg;
    return `<div class="meter">
        <div class="meter-top"><span class="meter-what">${what}</span><span class="meter-num"><b>${her}%</b> ${esc(label.toLowerCase())}</span></div>
        <div class="meter-bar" role="img" aria-label="${her}%, average ${avg}%"><i style="width:${her}%"></i><s style="left:${avg}%"></s></div>
        <p class="meter-avg">Average for similar contractors: <b>${avg}%</b> (${good} of ${total})${diff
          ? ` · ${Math.abs(diff)} points ${diff > 0 ? "above" : "below"}` : ""}</p>
      </div>`;
  }

  function forwardHTML(c) {
    const r = c.readiness, f = c.completion, ev = c.evidence, ce = c.completion_evidence;
    return `<h2 class="q">Will ${esc(firstName(c))} do well here?</h2>
      ${meter("Rated 4+ by the client after learning the new skill", r.p, r.label, ev.rated_4_plus, ev.total)}
      ${meter(`Finishes the ${ce.contract_months}-month contract`, f.p, f.label, ce.finished, ce.total)}
      <p class="fine">The dark line is the average. Similar = rated ${ev.like_her.min_rating}+ before. Sample data: the models learned from
        ${data.scan.skill_moves} past skill moves and ${data.scan.past_contracts} past ${ce.contract_months}-month contracts, without name, age or address.</p>`;
  }

  // Looks ahead: the recommended next step, why it is worth it, and the plan.
  function aheadHTML(c, task) {
    const t = c.trend, d = c.demand, course = c.course;
    const max = Math.max(t?.open_now || 0, t?.open_six_months_ago || 0, 1);
    const bar = (label, n) => `<div class="dbar"><span>${label}</span><span class="dbar-track"><i style="width:${(n / max) * 100}%"></i></span><b>${n}</b></div>`;
    const plan = [
      `${STEPS[0]}: work sample, ${task.rows.length} lines`,
      `${STEPS[1]}: the ${course.weeks}-week course`,
      `${STEPS[2]}: live retest with a recruiter`,
    ];
    return `<h2 class="q">What should ${esc(firstName(c))} learn next?</h2>
      <div class="next">
        <p class="next-k">Recommended next step</p>
        <p class="next-title">${esc(course.course)} <span class="next-meta">${course.weeks} weeks · $${course.cost_usd} · paid by Robert Half</span></p>
        ${t ? `<div class="demand"><p class="next-why">Open orders that need ${chip(esc(c.missing[0]), "amber dashed")}</p>
          ${bar(t.six_months_ago, t.open_six_months_ago)}${bar("Now", t.open_now)}</div>` : ""}
        ${d ? `<p class="next-gain">Once certified, she qualifies for all <b>${d.open_orders}</b>, this one included.</p>` : ""}
        <div class="next-act"><ol class="plan">${plan.map((x, i) => `<li><span class="step-num">${i + 1}</span>${x}</li>`).join("")}</ol>
          <button class="btn" id="test-gap">${STEPS[0]}</button></div>
      </div>`;
  }

  // ---------- The later beats: Test the gap, Close the gap, Certify ----------
  function stepsHTML() {
    const at = { profile: 0, sample: 0, later: 2, certified: 3 }[state.stage] ?? 0;
    const done = (i) => i < at || (i === 0 && state.graded) || (i === 1 && state.courseCompleted);
    return `<ol class="steps">${STEPS.map((s, i) =>
      `<li class="${done(i) ? "done" : i === at ? "now" : ""}">${done(i) ? ICON.check(22) : `<span class="step-num">${i + 1}</span>`}${s}</li>`).join("")}</ol>`;
  }

  // The steps run across the top; her name sits under them, with an optional note and her two tabs.
  function head(c, aside = "") {
    return `${stepsHTML()}<div class="p-head"><div class="p-name">${esc(c.name)}</div><div class="p-aside">${aside}${tabsHTML("osa")}</div></div>`;
  }

  // Her two tabs during the later beats: the One Skill Away flow and the submitted résumé.
  const tabsHTML = (on) => `<div class="p-tabs" role="tablist">
      <button role="tab" data-tab="osa" aria-selected="${on === "osa"}">One Skill Away</button>
      <button role="tab" data-tab="resume" aria-selected="${on === "resume"}">Résumé</button></div>`;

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
    return `${head(c, `<div class="sent">Sent to ${esc(firstName(c))} · completed in ${ANSWER_MIN} min</div>`)}
      ${tableHTML(task, result ? grade.marks : null)}
      ${result
        ? `<div class="result">
             <div class="result-num">${result.score} of ${result.out_of}</div>
             <div><div class="result-line">${missed ? `Missed the ${esc(short(missed.kind))} error. Week ${missed.week} covers it.` : "Found every error."}</div>
               <div class="course-meta">Next step: ${esc(course.course)} · ${course.weeks} weeks · $${course.cost_usd} · paid by Robert Half</div></div>
             <button class="btn ghost" id="skip">Demo: skip ahead two weeks</button>
             <details class="answer"><summary>Show answer</summary><p>${esc(grade.answer)}</p></details>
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
    return `<div class="strip"><p><b>${d.open_orders - 1}</b>more open orders need this skill</p>
        <p><b>${d.one_course_away - 1}</b>contractors one course away</p></div>`;
  }

  async function renderPanel() {
    const panel = $("#panel");
    if (state.analyzing) return;   // analyze() owns the band while it runs
    panel.className = "band panel";
    if (state.resumeOf) {
      panel.innerHTML = resumeDocHTML(resumeFor(state.resumeOf));
      return;
    }
    if (!state.ran) {
      panel.className = "band panel stakes-panel";
      panel.innerHTML = stakesHTML();
      $("#run").addEventListener("click", run);
      return;
    }
    if (state.peek) {
      const p = byId(state.peek);
      const rec = p.summary ? await get(`/candidate/${p.candidate_id}`) : null;
      panel.innerHTML = personHTML(p, rec, null);
      $("#send-sample")?.addEventListener("click", () => { state.sent[p.candidate_id] = true; renderPanel(); renderCands(); });
      return;
    }
    const c = state.selected && byId(state.selected);
    if (!c || state.stage === "idle") {
      panel.innerHTML = `<p class="empty">Select a candidate.</p>`;
      return;
    }
    if (state.stage === "profile") {
      const [rec, task] = await Promise.all([get(`/candidate/${c.candidate_id}`), get(`/worksample/${c.candidate_id}`)]);
      panel.innerHTML = personHTML(c, rec, task);
      $("#test-gap")?.addEventListener("click", testGap);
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

  // ---------- The analysis: what matching and the models do, step by step (~3 s) ----------
  // Every count is read from the page data, which the server counts from the data files.
  // Each candidate's status shows in their own row in the candidates band above.
  let runId = 0;
  function analysisPlan() {
    const d = data.one_skill_away[0];
    const record = (c) => c.completion ? c.completion.reason : "No Robert Half placements";
    const verdictText = (c) => data.one_skill_away.includes(c) ? [`One skill short: ${c.missing[0]}`, "amber"]
      : data.not_proven.includes(c) ? ["Not a proven match", ""] : ["New to Robert Half", ""];
    const n = data.order.must_know.length;
    return {
      steps: [
        { text: `Searching ${data.scan.contractors} contractors`, count: 0,
          sub: `Reading each résumé for the ${n} must-know skills`,
          status: (c) => [`${resumeFor(c.candidate_id).skills.length} of ${n} skills on résumé`, ""] },
        { text: "Checking Robert Half placement records", count: 1,
          sub: `${data.scan.placement_records} past placements: ratings and finished contracts`,
          status: (c) => [record(c), ""] },
        { text: "Finding who's one skill short",
          sub: `Strong placement record and ${n - 1} of ${n} skills`, status: verdictText },
        { text: `Predicting who can learn it (trained on ${data.scan.skill_moves} past skill moves)`, count: 2,
          sub: d ? `Comparing ${firstName(d)} with ${d.evidence.total} similar contractors` : "",
          status: (c) => c === d ? [`${pct(d.readiness.p)} likely to be rated 4+`, "green"] : verdictText(c) },
      ],
      counters: [
        [data.scan.contractors, "résumés read"],
        [data.scan.placement_records, "placement records checked"],
        [data.scan.skill_moves, "past skill moves compared"],
        [d ? d.evidence.total : 0, "similar contractors found"],
      ],
    };
  }

  function countUp(el, to, ms) {
    const t0 = performance.now(), me = runId;
    const tick = (t) => {
      if (me !== runId) return;
      const k = Math.min(1, (t - t0) / ms);
      el.textContent = Math.round(to * (1 - (1 - k) ** 2)).toLocaleString("en-US");
      if (k < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  function run() {
    state.ran = true;
    analyze();
  }

  async function analyze() {
    const me = ++runId;
    const plan = analysisPlan();
    state.analyzing = true;
    renderCands();
    const panel = $("#panel");
    panel.className = "band panel analysis";
    panel.innerHTML = `
      <div class="an-head">
        <h2 class="an-title">Checking ${data.scan.contractors} résumés against Robert Half records</h2>
        <button class="skip" id="an-skip">Skip</button></div>
      <div class="an-progress"><div class="an-bar"><i id="an-fill"></i></div><span id="an-step">Step 1 of ${plan.steps.length}</span></div>
      <div class="an-counters">${plan.counters.map(([, label], i) =>
        `<div class="an-counter"><b id="an-c${i}">0</b><span>${label}</span></div>`).join("")}</div>
      <ol class="scan-steps">${plan.steps.map((s, i) => `<li id="an-s${i}"><span class="dot"></span>
        <span><span class="st-t">${esc(s.text)}</span><span class="st-s">${esc(s.sub)}</span></span></li>`).join("")}</ol>`;
    $("#an-skip").addEventListener("click", finishAnalysis);
    const fill = $("#an-fill");
    for (let i = 0; i < plan.steps.length; i++) {
      const step = plan.steps[i];
      $(`#an-s${i}`).className = "on";
      $("#an-step").textContent = `Step ${i + 1} of ${plan.steps.length}`;
      fill.style.transition = `width ${STEP_MS}ms linear`;
      fill.style.width = `${((i + 1) / plan.steps.length) * 100}%`;
      if (step.count === 0) countUp($("#an-c0"), plan.counters[0][0], STEP_MS);
      if (step.count === 1) countUp($("#an-c1"), plan.counters[1][0], STEP_MS);
      if (step.count === 2) { countUp($("#an-c2"), plan.counters[2][0], STEP_MS); countUp($("#an-c3"), plan.counters[3][0], STEP_MS); }
      await wait(STEP_MS);
      if (me !== runId) return;
      const li = $(`#an-s${i}`);
      li.className = "ok";
      li.querySelector(".dot").outerHTML = ICON.solid(22);
      for (const c of people()) {
        const [text, tone] = step.status(c);
        const el = $(`#st-${c.candidate_id}`);
        if (!el) continue;
        el.textContent = text;
        el.className = `c-status ${tone}`;
      }
    }
    $("#an-step").textContent = "Done";
    await wait(700);
    if (me === runId) finishAnalysis();
  }

  function finishAnalysis() {
    runId++;
    state.analyzing = false;
    if (data.one_skill_away.length) {
      state.selected = data.one_skill_away[0].candidate_id;
      state.stage = "profile";
      state.look = "back";
    }
    renderCands();
    renderPanel();
  }

  function select(id) {
    if (state.selected === id) return;
    Object.assign(state, { selected: id, stage: "profile", look: "back", peek: null, graded: false, courseCompleted: false, certified: null, firstRecord: {} });
    renderCount();
    renderStatus();
    renderCands();
    renderPanel();
  }

  async function testGap() {
    state.stage = "sample";
    state.candsOpen = false;   // the candidates fold to one line; the work sample takes the room
    renderCands();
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
    renderCands();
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
    renderCount();            // the count goes to 1, her verdict, the sixth chip
    renderCands();
    await wait(STAGGER_MS);
    renderStatus();           // the order filled, last
  }

  // ---------- The submitted résumé ----------
  // On its own (before matching, or beside the later beats) and as the Résumé tab of a person.
  function resumeDocHTML(r) {
    const mine = state.selected === r.candidate_id && state.stage !== "idle";  // her One Skill Away tab is beside it
    return `<div class="p-head doc-head"><div><div class="p-name">${esc(r.name)}</div>
          <p class="doc-meta">Submitted résumé · ${esc(r.title)} · ${r.years_experience} years</p></div>
        <div class="p-aside">${mine ? tabsHTML("resume") : `<button class="btn ghost" data-close>Close</button>`}</div></div>
      ${docHTML(r)}`;
  }

  function docHTML(r) {
    const shown = r.jobs.slice(0, 6);
    return `<div class="doc">
        <div class="doc-col">
          <h3 class="doc-k">Summary</h3><p class="doc-summary">${esc(r.summary)}</p>
          <h3 class="doc-k">Highlights</h3><ul class="doc-points">${r.highlights.map((h) => `<li>${esc(h)}</li>`).join("")}</ul>
          <h3 class="doc-k">Must-know skills on résumé · ${r.skills.length} of ${r.of}</h3>
          <div class="chips">${r.skills.map((s) => chip(esc(s))).join("")}</div>
        </div>
        <div class="doc-col">
          <h3 class="doc-k">Experience</h3>
          <ul class="doc-jobs">${shown.map((j) => `<li><b>${esc(j.title)}</b><span>${esc(j.company)} · ${esc(j.years)}</span></li>`).join("")}</ul>
          ${r.jobs.length > shown.length ? `<p class="doc-more">and ${r.jobs.length - shown.length} more</p>` : ""}
        </div>
      </div>`;
  }

  function openResume(id) {
    if (state.analyzing) return;
    state.resumeOf = state.resumeOf === id ? null : id;
    renderPanel();
    renderCands();
  }

  $("#panel").addEventListener("click", (e) => {
    const look = e.target.closest("[data-look]");
    const tab = e.target.closest("[data-tab]");
    if (look) {
      state.look = look.dataset.look;
      renderPanel();
    } else if (tab) {
      state.resumeOf = tab.dataset.tab === "resume" ? state.selected : null;
      renderPanel();
      renderCands();
    } else if (e.target.closest("[data-close]")) {
      state.resumeOf = null;
      renderPanel();
      renderCands();
    }
  });
  renderOrder();
  renderCands();
  renderPanel();
})();
