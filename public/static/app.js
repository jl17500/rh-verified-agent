// One Skill Away — page logic. Everything shown comes from the server, which replays cached data.
// A reload always starts from the beginning: nothing here is stored.
// Layout: full-width bands stacked top to bottom: the order, the candidates, then one detail band.
(() => {
  const page = JSON.parse(document.getElementById("page-data").textContent);
  const data = { orders: page.orders, skip_ahead_to: page.skip_ahead_to };
  let job = null;                 // the open job's order id
  const saved = {};               // order id -> that job's progress, kept when you switch jobs
  const filled = new Set();       // jobs a certification filled in this visit (the board counts them)
  const searched = new Set();     // jobs where "Find the talent" has run (their proven matches show)
  const STEPS = ["Test the gap", "Close the gap", "Certify"];
  const CAPTION_MS = 1200;
  const STAGGER_MS = 333;   // ending: badge, then the count, then the order filled
  const ANSWER_MIN = 18;    // demo: how long her saved answer took
  const STEP_MS = 650;      // each step of the analysis (~3 s in all)
  const fresh = () => ({
    view: "orders",      // orders (every open order) | order (this order's candidates)
    orderQuery: "",      // the open-orders search box
    shown: false,        // Danielle's flow is open in the detail band
    ran: false,          // "Find the talent" was clicked: the model has run
    analyzing: false,    // the analysis plays in the detail band
    candsOpen: false,    // with someone open below, the candidates fold to one line; this opens them
    query: "",           // the candidates search box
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
    submitted: {},       // candidate id -> submitted to the client (this page only)
    fetched: {},         // url -> json
  });
  const state = fresh();

  const $ = (sel, root = document) => root.querySelector(sel);
  const esc = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[ch]);
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const get = async (url) => (state.fetched[url] ??= await (await fetch(url)).json());
  const short = (kind) => String(kind).replace(/ mismatch$/, "");
  const pct = (x) => `${Math.round(x * 100)}%`;
  const money = (v) => `$${Math.round(v / 1000)}K`;
  const people = () => [...data.proven, ...data.one_skill_away, ...data.not_proven, ...data.new_to_rh];
  const isProven = (c) => data.proven.includes(c);
  const byId = (id) => people().find((c) => c.candidate_id === id);
  const resumeFor = (id) => data.resumes.find((r) => r.candidate_id === id);
  const firstName = (c) => c.name.split(" ")[0];
  const isCertified = (c) => state.certified?.candidate_id === c.candidate_id;
  const inFlow = () => ["sample", "later", "certified"].includes(state.stage) && !state.peek && !state.resumeOf;
  // The detail band shows only once someone is open: a résumé, a person, or Danielle's flow.
  const panelOpen = () => Boolean(state.resumeOf || state.peek || (state.selected && state.shown));
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const day = (iso) => `${MONTHS[Number(iso.slice(5, 7)) - 1]} ${Number(iso.slice(8, 10))}`;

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
    doc: (s = 19) =>
      `<svg viewBox="0 0 20 20" width="${s}" height="${s}" aria-hidden="true"><path d="M5 2.5h7l3.5 3.5v11.5H5z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M12 2.5V6h3.5M7.7 9.5h4.8M7.7 12.2h4.8M7.7 14.9h3" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>`,
    x: (s = 16) =>
      `<svg viewBox="0 0 20 20" width="${s}" height="${s}" aria-hidden="true"><path d="M5 5l10 10M15 5L5 15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>`,
    seal:
      '<svg viewBox="0 0 40 40" width="44" height="44" aria-hidden="true"><circle cx="20" cy="20" r="18" fill="#1F7A57"/><circle cx="20" cy="20" r="14.5" fill="none" stroke="#FFFFFF" stroke-opacity=".45" stroke-width="1"/><path d="M13.5 20.5l4.5 4.5 8.5-9.5" fill="none" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  };

  // ---------- The first screen: every open order ----------
  // Proven matches per order are counted on the server with the same rule as the order screen.
  function renderOrders() {
    // Once she is certified here, this order has its proven match on the board too.
    const proven = (o) => (searched.has(o.order_id) ? o.proven : 0) + (filled.has(o.order_id) ? 1 : 0);
    const all = data.orders, none = all.filter((o) => proven(o) === 0).length;
    $("#orders-status").innerHTML = `<b>${none}</b> of ${all.length} have no proven match`;
    const band = $("#orders");
    band.innerHTML = `<div class="rows"><div class="crow orow ohead" aria-hidden="true"><span>ID</span><span>Title</span><span>Location</span>
          <span>Opened</span><span class="num">Skills needed</span><span class="num">Proven matches</span><span></span></div>
        ${all.map((o) => {
        const cells = `<span class="o-id">${esc(o.order_id)}</span><span class="c-name">${esc(o.title)}</span>
          <span class="c-text">${esc(o.location)}</span><span class="c-text">${day(o.opened)}</span>
          <span class="c-text num">${o.must_know.length}</span>
          <span class="num o-proven${proven(o) ? " some" : ""}">${proven(o)}</span>`;
        const q = `data-q="${esc(o.must_know.join(" "))}"`;
        return o.clickable
          ? `<button class="crow orow open" data-order="${esc(o.order_id)}" ${q}>${cells}<span class="c-go">Open ›</span></button>`
          : `<div class="crow orow" ${q}>${cells}<span class="c-go"></span></div>`;
      }).join("")}
        <p class="no-match" id="no-order" hidden>No jobs match.</p></div>`;
    band.querySelectorAll("[data-order]").forEach((b) => b.addEventListener("click", () => openJob(b.dataset.order)));
    filterOrders();
  }

  function filterOrders() {
    const q = state.orderQuery.trim().toLowerCase();
    let shown = 0;
    $("#orders").querySelectorAll(".orow:not(.ohead)").forEach((r) => {
      r.hidden = Boolean(q) && !`${r.textContent} ${r.dataset.q}`.toLowerCase().includes(q);
      shown += !r.hidden;
    });
    $("#no-order").hidden = shown > 0;
  }

  // Open orders -> this order, and back. Nothing about the order resets on the way.
  function setView(view) {
    state.view = view;
    const orders = view === "orders";
    $("#orders-head").hidden = !orders;
    $("#orders").hidden = !orders;
    $("#order-head").hidden = orders;
    $("#cands").hidden = orders;
    // The app bar's breadcrumb: Open orders, then this order when it is open.
    $("#crumb-order").hidden = orders;
    $("#crumb-order").textContent = job ?? "";
    if (orders) $("#back").setAttribute("aria-current", "page"); else $("#back").removeAttribute("aria-current");
    if (orders) { runId++; if (state.analyzing) { state.analyzing = false; state.ran = false; } $("#panel").hidden = true; renderOrders(); return; }
    renderOrder();
    renderCands();
    renderPanel();
  }

  // ---------- The order ----------
  function renderOrder() {
    const o = data.order;
    $("#job-title").textContent = o.title;
    $("#order-facts").textContent = `${parseInt(o.terms, 10)}-month contract · ${o.location} · ${o.rate} bill rate`;
    renderMust();
    renderCount();
    renderStatus();
  }

  // The must-know skills as one quiet line. With a one-skill-away contractor open, only her missing
  // skill is marked (amber); once she is certified it turns green.
  function renderMust() {
    const o = data.order;
    const c = state.selected && !state.peek && data.one_skill_away.find((x) => x.candidate_id === state.selected);
    const done = c && isCertified(c);
    $("#must").hidden = panelOpen();   // once someone is open, their gap shows in the detail band
    $("#must").innerHTML = `<span class="must-k">Must know</span> ${o.must_know.map((s) => {
      const cls = c && c.missing.includes(s) ? (done ? "closed" : "gap") : "";
      return `<span${cls ? ` class="${cls}"` : ""} title="${esc(o.skill_notes?.[s] || "")}">${esc(s)}</span>`;
    }).join(" · ")}`;
  }

  // The count beside the title, then (last, when she is certified) what the order is worth.
  // A certification fills the job only when it had no proven match (the server says which).
  const certFilled = () => state.certified?.order_status === "Filled";
  const submittedAny = () => data.proven.some((c) => state.submitted[c.candidate_id]);

  function renderCount() {
    const found = state.ran && !state.analyzing ? data.proven.length : 0;
    const n = found + (certFilled() ? 1 : 0);
    $("#proven-count").textContent = n;
    $("#proven-label").textContent = n === 1 ? "proven match" : "proven matches";
  }

  function renderStatus() {
    const filled = certFilled() || submittedAny(), ready = state.ran && !state.analyzing && data.proven.length > 0;
    $("#status").dataset.state = filled || ready ? "filled" : "risk";
    $("#status-text").textContent = `· ${money(data.order_value)} ${filled ? "job filled" : ready ? "ready to fill" : "at risk"}`;
  }

  // ---------- The candidates: one row each, the same facts for everyone ----------
  function verdict(c) {
    if (isProven(c)) return state.submitted[c.candidate_id] ? chip("Submitted to client", "green pop") : chip("Proven match", "green");
    if (isCertified(c)) return chip("Certified", "green pop");
    if (data.one_skill_away.includes(c)) return chip("One skill away", "amber");
    if (data.not_proven.includes(c)) return chip("Not a proven match");
    const first = state.firstRecord[c.candidate_id];
    if (first) return chip(`First record: ${first.result.score} of ${first.result.out_of}`, first.first_record ? "green pop" : "amber");
    return state.sent[c.candidate_id] ? chip("Sample sent", "amber") : chip("New to Robert Half");
  }

  const searchHTML = () =>
    `<input class="search" id="find" type="search" placeholder="Search by name or skill" aria-label="Search candidates" autocomplete="off">`;

  // Show only the rows that match the search box (name, verdict or reason).
  function filterRows() {
    const q = state.query.trim().toLowerCase();
    let shown = 0;
    $("#cands").querySelectorAll(".crow").forEach((r) => {
      r.hidden = Boolean(q) && !`${r.textContent} ${r.dataset.q}`.toLowerCase().includes(q);
      shown += !r.hidden;
    });
    const none = $("#no-match");
    if (none) none.hidden = shown > 0;
  }

  // One plain reason per person, from their record (the numbers behind it are in Looks back).
  function reason(c) {
    const s = c.summary;
    if (isProven(c)) return `Finished ${s.placements - s.early_exits} of ${s.placements} contracts · all ${c.of} skills`;
    if (data.one_skill_away.includes(c)) {
      const done = `Finished ${s.placements - s.early_exits} of ${s.placements} contracts`;
      return isCertified(c) ? `${done} · all ${c.of} skills` : `${done} · missing ${esc(c.missing[0])}`;
    }
    if (s) return `Rated ${s.avg_rating}★ · left ${s.early_exits} of ${s.placements} contracts early`;
    const first = state.firstRecord[c.candidate_id];
    if (first) return `Work sample scored ${first.result.score} of ${first.result.out_of}`;
    return state.sent[c.candidate_id] ? "Work sample sent" : "No Robert Half placements yet";
  }

  // Each row also searches on the skills its résumé names.
  const skillsOf = (id) => esc(resumeFor(id).skills.join(" "));
  const row = (attrs, name, mid, text, end = "") =>
    `<button class="crow" ${attrs}><span class="c-name">${esc(name)}</span><span class="c-mid">${mid}</span>
      <span class="c-text">${text}</span><span class="c-go" aria-hidden="true">${end}</span></button>`;

  // Before matching (and while it runs): every résumé, each one click from the document.
  // While matching runs, each person's status replaces what their résumé claims.
  function resumesHTML() {
    return `<div class="band-head"><h2>Candidates</h2>${searchHTML()}
        ${panelOpen() && !state.analyzing ? `<button class="link" data-cands>Hide</button>` : ""}</div>
      <div class="rows">${data.resumes.map((r) => row(
        `data-resume="${r.candidate_id}" data-q="${skillsOf(r.candidate_id)}"${state.resumeOf === r.candidate_id ? ' aria-current="true"' : ""}`, r.name,
        chip(`${r.skills.length} of ${r.of} skills on résumé`),
        `<span class="c-status" id="st-${r.candidate_id}">${state.analyzing ? "Checking…" : ""}</span>`,
        state.analyzing ? "" : "Résumé ›")).join("")}
        <p class="no-match" id="no-match" hidden>No candidates match.</p>
      </div>
      ${state.ran ? "" : `<div class="run-bar"><button class="btn big" id="run">Find the talent</button></div>`}`;
  }

  // After matching: the same three people, each with a verdict and one reason.
  function compareHTML() {
    const on = state.peek || (state.resumeOf ? null : state.selected);
    return `<div class="band-head"><h2>Candidates</h2>${searchHTML()}
        ${panelOpen() ? `<button class="link" data-cands>Hide</button>` : ""}</div>
      <div class="rows">${people().map((c) => row(
        `data-person="${c.candidate_id}" data-q="${skillsOf(c.candidate_id)}"${on === c.candidate_id ? ' aria-current="true"' : ""}`, c.name,
        verdict(c), reason(c), "›").replace('class="crow"',
          !panelOpen() && isProven(c) ? 'class="crow pick-green"' : !panelOpen() && data.one_skill_away.includes(c) ? 'class="crow pick"' : 'class="crow"')).join("")}
        <p class="no-match" id="no-match" hidden>No candidates match.</p>
      </div>`;
  }

  // With someone open below, the candidates fold to one line of names; the open one is bold.
  function foldedHTML() {
    const on = state.peek || state.resumeOf || state.selected;
    const pick = (attr, id, name) =>
      `<button class="c-pick" ${attr}="${id}"${on === id ? ' aria-current="true"' : ""}>${esc(name)}</button>`;
    return `<div class="cands-line"><h2>Candidates</h2>
        ${state.ran
          ? people().map((c) => pick("data-person", c.candidate_id, c.name)).join("")
          : data.resumes.map((r) => pick("data-resume", r.candidate_id, r.name)).join("")}
        <button class="link" data-cands>Show all</button></div>`;
  }

  function renderCands() {
    const band = $("#cands");
    const folded = !state.analyzing && panelOpen() && !state.candsOpen;
    band.className = `band cands${folded ? " folded" : ""}`;
    band.innerHTML = folded ? foldedHTML() : !state.ran || state.analyzing ? resumesHTML() : compareHTML();
    $("#run", band)?.addEventListener("click", run);
    band.querySelectorAll("[data-person]").forEach((b) => b.addEventListener("click", () => choose(b.dataset.person)));
    band.querySelectorAll("[data-resume]").forEach((b) => b.addEventListener("click", () => openResume(b.dataset.resume)));
    band.querySelectorAll("[data-cands]").forEach((b) => b.addEventListener("click", () => {
      state.candsOpen = !state.candsOpen;
      renderCands();
    }));
    const find = $("#find", band);
    if (find) {
      find.value = state.query;
      find.addEventListener("input", () => { state.query = find.value; filterRows(); });
      filterRows();
    }
    renderMust();
  }

  // Danielle (one skill away) opens her flow where it stands; anyone else opens beside it,
  // without resetting her progress.
  function choose(id) {
    Object.assign(state, { resumeOf: null, look: "back", candsOpen: false });
    if (data.one_skill_away.some((c) => c.candidate_id === id)) {
      state.peek = null;
      if (state.selected !== id) { select(id); return; }
      state.shown = true;
    } else {
      state.peek = id;
    }
    renderCands();
    renderPanel();
  }

  // ---------- The detail band ----------
  // A person: verdict first, then one question per tab.
  const LOOKS = [["back", "Looks back"], ["forward", "Looks forward"], ["ahead", "Looks ahead"]];

  // The submitted résumé: one round icon beside the three Looks, not a step of its own.
  // Close: a round × at the band's top right; the full candidate list comes back.
  const closeBtn = () => `<button class="x-btn" data-close aria-label="Close" title="Close">${ICON.x()}</button>`;
  const docBtn = (open, attr) =>
    `<button class="doc-btn" ${attr} aria-pressed="${open}" aria-label="Résumé" title="Résumé">${ICON.doc()}</button>`;

  function personHTML(c, rec, task) {
    // One skill away and proven matches get all three Looks; anyone else only their record.
    const tabs = data.one_skill_away.includes(c) || isProven(c) ? LOOKS : LOOKS.filter(([k]) => k === "back");
    const look = state.look === "resume" ? "resume" : tabs.some(([k]) => k === state.look) ? state.look : "back";
    const body = look === "forward" ? (isProven(c) ? provenForwardHTML(c) : forwardHTML(c))
      : look === "ahead" ? (isProven(c) ? prepHTML(c) : aheadHTML(c, task))
      : look === "resume" ? docHTML(resumeFor(c.candidate_id))
      : backHTML(c, rec);
    // With only Looks back to show (no record to predict from), there is nothing to switch between.
    const switcher = tabs.length > 1
      ? `<div class="look-tabs" role="tablist" style="--n:${tabs.length}">${tabs.map(([k, t]) =>
          `<button role="tab" data-look="${k}" aria-selected="${k === look}">${t}</button>`).join("")}</div>` : "";
    return `<div class="p-top${switcher ? "" : " solo"}"><div class="p-who"><span class="p-name">${esc(c.name)}</span>${verdict(c)}</div>
        ${switcher}
        ${docBtn(look === "resume", 'data-look="resume"')}
        ${closeBtn()}</div>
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
        : sent ? chip("Work sample sent", "amber")
        : c.path === "work_sample" ? `<button class="btn" id="send-sample">Send work sample</button>` : "";
      return `${q}<p class="look-note">No Robert Half placements yet.</p><div class="actions">${action}</div>`;
    }
    const s = c.summary;
    const n = (v, one, many) => `<b>${v}</b> ${v === 1 ? one : many}`;
    return `${q}
      <p class="look-sum"><b>${s.placements - s.early_exits} of ${s.placements}</b> contracts finished · <b>${s.avg_rating}★</b> average client rating ·
        ${n(s.extensions, "extension", "extensions")} · ${n(s.rehire_requests, "rehire request", "rehire requests")}</p>
      ${isProven(c) ? `<div class="actions">${state.submitted[c.candidate_id] ? chip("Submitted to client", "green pop")
        : `<button class="btn" id="submit-client">Submit to client</button>`}<span class="hint">Has all ${c.of} must-know skills and a clean record: ready to go, no course needed.</span></div>` : ""}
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
      <p class="fine">Line = average for contractors rated ${ev.like_her.min_rating}+ · sample data · no name, age or address used</p>`;
  }

  // A proven match has no skill to learn: Looks forward is only whether they finish the contract.
  function provenForwardHTML(c) {
    const f = c.completion, ce = c.completion_evidence;
    return `<h2 class="q">Will ${esc(firstName(c))} do well here?</h2>
      ${meter(`Finishes the ${ce.contract_months}-month contract`, f.p, f.label, ce.finished, ce.total)}
      <p class="fine">Line = average for contractors rated ${ce.min_rating}+ · sample data · no name, age or address used</p>`;
  }

  // Looks ahead for a proven match: no course needed, only optional prep for this client (courses.csv).
  function prepHTML(c) {
    const p = data.prep;
    return `<h2 class="q">Does ${esc(firstName(c))} need a course?</h2>
      <div class="next">
        <p class="next-k">Optional prep for this job</p>
        ${p ? `<p class="next-title">${esc(p.course)} <span class="next-meta">${p.days} day${p.days === 1 ? "" : "s"} · $${p.cost_usd}</span></p>
          <p class="next-why">${esc(p.topics)}</p>
          <div class="next-act">${chip("Start date unchanged", "green")}</div>`
        : `<p class="next-title">None needed.</p>`}
      </div>`;
  }

  // Looks ahead: the recommended next step, why it is worth it, and the plan.
  function aheadHTML(c, task) {
    const t = c.trend, d = c.demand, course = c.course;
    const max = Math.max(t?.open_now || 0, t?.open_six_months_ago || 0, 1);
    const bar = (label, n) => `<div class="dbar"><span>${label}</span><span class="dbar-track"><i style="width:${(n / max) * 100}%"></i></span><b>${n}</b></div>`;
    return `<h2 class="q">What should ${esc(firstName(c))} learn next?</h2>
      <div class="next">
        <p class="next-k">Recommended next step</p>
        <p class="next-title">${esc(course.course)} <span class="next-meta">${course.weeks} weeks · $${course.cost_usd} · paid by Robert Half</span></p>
        ${t ? `<div class="demand"><p class="next-why">Open jobs that need ${chip(esc(c.missing[0]), "amber dashed")}</p>
          ${bar(t.six_months_ago, t.open_six_months_ago)}${bar("Now", t.open_now)}</div>` : ""}
        ${d ? `<p class="next-gain">Once certified, ${c.pron || "she"} qualifies for all <b>${d.open_orders}</b>, this one included.</p>` : ""}
        <div class="next-act"><button class="btn" id="test-gap">${STEPS[0]}</button></div>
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

  // During the later beats the same résumé icon opens her résumé; pressed again, it returns to the flow.
  const tabsHTML = (on) => docBtn(on === "resume", `data-tab="${on === "resume" ? "osa" : "resume"}"`);

  // Both sides of the match, so every planted error shows: a wrong party or a reuse in "Matched to",
  // a wrong amount or currency in "AI match".
  const COLS = [["line", "#"], ["description", "Description"], ["gl_amount", "Amount"], ["matched_to", "Matched to"], ["matched_amount", "AI match"]];
  const num = (s) => Number(String(s).replace(/,/g, ""));

  // What was wrong with a flagged row, in a few words, read from the row itself.
  function why(kind, r) {
    if (/amount/.test(kind)) return `Off by $${Math.abs(num(r.gl_amount) - num(r.matched_amount)).toLocaleString("en-US")}`;
    if (/duplicate/.test(kind)) return "Matched twice";
    if (/vendor/.test(kind)) return "Wrong vendor";
    if (/counterparty/.test(kind)) return "Wrong entity";
    if (/intercompany|currency/.test(kind)) return `${r.gl_currency} matched to ${r.matched_currency}`;
    if (/customer/.test(kind)) return "Wrong customer";
    return short(kind);
  }

  function tableHTML(task, marks) {
    const byLine = Object.fromEntries((marks || []).map((m) => [m.line, m]));
    const cls = { line: "line", gl_amount: "num", matched_amount: "num", description: "desc", matched_to: "ref" };
    const rows = task.rows.map((r) => {
      const m = byLine[r.line];
      const mark = !m ? "" : m.status === "found"
        ? `<span class="pill found" title="Found">${ICON.tick(15)}${esc(why(m.kind, r))}</span>`
        : `<span class="pill missed" title="Missed">${ICON.warn(15)}Missed: ${esc(why(m.kind, r))}</span>`;
      // In a flagged row, the AI's value that differs from the ledger is marked.
      const diffAmt = m && num(r.gl_amount) !== num(r.matched_amount);
      const diffCur = m && r.gl_currency !== r.matched_currency;
      const diffRef = m && /duplicate|vendor|customer|counterparty/.test(m.kind);
      const cell = (k) => {
        if (k === "line") return esc(r.line);
        if (k === "matched_to") return diffRef ? `<span class="diff">${esc(r.matched_to)}</span>` : esc(r.matched_to);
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
        : `<p class="grading">Grading ${esc(firstName(c))}’s answer…</p>`}`;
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
          <span class="tick-sub">Passed${missed ? `: caught the ${esc(short(missed.kind))} error ${c.pron || "she"} missed` : ""}</span></span></div>
      </div>
      <div class="actions">${certified
        ? `<div class="badge">${ICON.seal}<div><div class="badge-title">${esc(certified.badge)}</div>
             <div class="badge-sub">${esc(c.name)} · ${esc(c.course.skill)} · ${new Date(`${data.skip_ahead_to}T00:00:00`).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}</div></div></div>`
        : `<button class="btn" id="certify">Certify</button><span class="hint" id="certify-note"></span>`}</div>
      ${certified && c.demand ? demandHTML(c, certified) : ""}
      ${certified ? "" : `<details class="retest"><summary>Show live retest</summary>${tableHTML(retest.task, retest.marks)}</details>`}`;
  }

  // After certification: every open job that needs the skill (from the server), and one fewer
  // contractor one course away, since she no longer counts.
  function demandHTML(c, certified) {
    return `<div class="strip"><p>${esc(firstName(c))} now qualifies for <b>${certified.qualifies_for}</b>open jobs that need ${esc(certified.skill)}</p>
        <p><b>${c.demand.one_course_away - 1}</b>contractors one course away</p></div>`;
  }

  async function renderPanel() {
    const panel = $("#panel");
    if (state.analyzing) return;   // analyze() owns the band while it runs
    panel.className = "band panel";
    panel.hidden = state.view !== "order" || !panelOpen();
    if (panel.hidden) return;
    if (state.resumeOf) {
      panel.innerHTML = resumeDocHTML(resumeFor(state.resumeOf));
      return;
    }
    if (state.peek) {
      const p = byId(state.peek);
      const rec = p.summary ? await get(`/candidate/${p.candidate_id}`) : null;
      panel.innerHTML = personHTML(p, rec, null);
      $("#submit-client")?.addEventListener("click", () => {
        state.submitted[p.candidate_id] = true;   // this page only: the job is filled
        renderPanel(); renderCands(); renderStatus();
      });
      $("#send-sample")?.addEventListener("click", () => { state.sent[p.candidate_id] = true; renderPanel(); renderCands(); });
      return;
    }
    const c = state.selected && byId(state.selected);
    if (!c || state.stage === "idle") {
      panel.innerHTML = `<p class="empty">Select a candidate.</p>`;
      return;
    }
    if (state.stage === "profile") {
      // Her profile needs only her record; the work sample loads at "Test the gap".
      const rec = await get(`/candidate/${c.candidate_id}`);
      panel.innerHTML = personHTML(c, rec, null);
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
    const verdictText = (c) => isProven(c) ? ["Proven match: all skills, clean record", "green"] : data.one_skill_away.includes(c) ? [`One skill short: ${c.missing[0]}`, "amber"]
      : data.not_proven.includes(c) ? ["Not a proven match", ""] : ["New to Robert Half", ""];
    const n = data.order.must_know.length;
    return {
      steps: [
        { text: `Reading ${data.scan.contractors} résumés`, count: 0,
          status: (c) => [`${resumeFor(c.candidate_id).skills.length} of ${n} skills on résumé`, ""] },
        { text: "Checking Robert Half placement records", count: 1,
          status: (c) => [record(c), ""] },
        { text: "Finding who's one skill short",
          status: verdictText },
        { text: `Predicting who can learn it (from ${data.scan.skill_moves} contractors who learned a new skill)`, count: 2,
          status: (c) => c === d ? [`${pct(d.readiness.p)} likely to be rated 4+`, "green"] : verdictText(c) },
      ],
      counters: [
        [data.scan.contractors, "résumés read"],
        [data.scan.placement_records, "past placements checked"],
        [data.scan.skill_moves, "contractors who learned a new skill"],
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
    Object.assign(state, { ran: true, resumeOf: null, peek: null, candsOpen: false });
    analyze();
  }

  async function analyze() {
    const me = ++runId;
    const plan = analysisPlan();
    state.analyzing = true;
    renderCands();
    const panel = $("#panel");
    panel.hidden = false;
    panel.className = "band panel analysis";
    panel.innerHTML = `
      <div class="an-head">
        <h2 class="an-title">Checking ${data.scan.contractors} résumés against Robert Half's past placements</h2>
      </div>
      <div class="an-progress"><div class="an-bar"><i id="an-fill"></i></div></div>
      <div class="an-counters">${plan.counters.map(([, label], i) =>
        `<div class="an-counter"><b id="an-c${i}">0</b><span>${label}</span></div>`).join("")}</div>
      <ol class="scan-steps">${plan.steps.map((s, i) => `<li id="an-s${i}"><span class="dot"></span>
        <span class="st-t">${esc(s.text)}</span></li>`).join("")}</ol>`;
    const fill = $("#an-fill");
    for (let i = 0; i < plan.steps.length; i++) {
      const step = plan.steps[i];
      $(`#an-s${i}`).className = "on";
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
    await wait(700);
    if (me === runId) finishAnalysis();
  }

  function finishAnalysis() {
    runId++;
    state.analyzing = false;
    searched.add(job);
    renderCount();
    renderStatus();
    renderCands();
    renderPanel();
  }

  function select(id) {
    if (state.selected === id) return;
    Object.assign(state, { selected: id, shown: true, stage: "profile", look: "back", peek: null, graded: false, courseCompleted: false, certified: null, firstRecord: {} });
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
    if (certFilled()) filled.add(job);   // a job with a proven match is not filled by her badge
    state.stage = "certified";
    await renderPanel();      // the badge
    await wait(STAGGER_MS);
    renderCount();            // where it fills the job: the count goes to 1, her verdict, the sixth chip
    renderCands();
    await wait(STAGGER_MS);
    renderStatus();           // the job filled, last (unchanged where a proven match fills it)
  }

  // ---------- The submitted résumé ----------
  // On its own (before matching, or beside the later beats) and as the Résumé tab of a person.
  function resumeDocHTML(r) {
    const mine = state.selected === r.candidate_id && state.stage !== "idle";  // her One Skill Away tab is beside it
    return `<div class="p-head doc-head"><div><div class="p-name">${esc(r.name)}</div>
          <p class="doc-meta">Submitted résumé · ${esc(r.title)} · ${r.years_experience} years</p></div>
        <div class="p-aside">${mine ? tabsHTML("resume") : closeBtn()}</div></div>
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
      const k = look.dataset.look;
      if (k === "resume" && state.look === "resume") state.look = state.prevLook || "back";  // the icon toggles
      else { if (k === "resume") state.prevLook = state.look; state.look = k; }
      renderPanel();
    } else if (tab) {
      state.resumeOf = tab.dataset.tab === "resume" ? state.selected : null;
      renderPanel();
      renderCands();
    } else if (e.target.closest("[data-close]")) {
      Object.assign(state, { resumeOf: null, peek: null, shown: false, candsOpen: false });
      renderPanel();
      renderCands();
    }
  });
  $("#back").addEventListener("click", () => setView("orders"));
  $("#find-order").addEventListener("input", (e) => { state.orderQuery = e.target.value; filterOrders(); });
  function openJob(id) {
    if (id !== job) {
      runId++;                                   // stop an analysis that is still playing
      if (job) saved[job] = { ...state, analyzing: false };
      for (const k of Object.keys(data)) if (k !== "orders" && k !== "skip_ahead_to") delete data[k];
      Object.assign(data, page.jobs[id]);
      for (const k of Object.keys(state)) delete state[k];
      Object.assign(state, saved[id] || fresh());
      job = id;
    }
    setView("order");
  }
  Object.assign(data, page.jobs[page.first_job]); job = page.first_job;
  setView("orders");
})();
