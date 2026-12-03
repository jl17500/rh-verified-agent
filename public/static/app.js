// One Skill Away — page logic. Everything shown comes from the server, which replays cached data.
// A reload always starts from the beginning: nothing here is stored.
(() => {
  const data = JSON.parse(document.getElementById("page-data").textContent);
  const STEPS = ["Test the gap", "Close the gap", "Certify"];
  const state = {
    on: false,           // "One skill away" toggle
    selected: null,      // candidate id in the right panel
    stage: "idle",       // idle | profile | sample | later | certified
    graded: false,
    courseCompleted: false,
    certified: null,     // certify response
    fetched: {},         // url -> json
  };

  const $ = (sel, root = document) => root.querySelector(sel);
  const esc = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[ch]);
  const plural = (n, one, many) => `${n} ${n === 1 ? one : many || one + "s"}`;
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const get = async (url) => (state.fetched[url] ??= await (await fetch(url)).json());

  // ---------- Icons ----------
  const ICON = {
    check: (s = 18) =>
      `<svg viewBox="0 0 20 20" width="${s}" height="${s}" aria-hidden="true"><circle cx="10" cy="10" r="9.5" fill="#E4EFE7"/><path d="M6 10.4l2.6 2.6L14 7.4" fill="none" stroke="#2E7650" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    solid: (s = 22) =>
      `<svg viewBox="0 0 20 20" width="${s}" height="${s}" aria-hidden="true"><circle cx="10" cy="10" r="10" fill="#2E7650"/><path d="M6 10.4l2.6 2.6L14 7.4" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    warn: (s = 16) =>
      `<svg viewBox="0 0 20 20" width="${s}" height="${s}" aria-hidden="true"><path d="M10 1.8L19 17.5H1z" fill="#B8341E" stroke="#B8341E" stroke-width="1.2" stroke-linejoin="round"/><path d="M10 7.5v4.6" stroke="#fff" stroke-width="1.9" stroke-linecap="round"/><circle cx="10" cy="14.6" r="1.1" fill="#fff"/></svg>`,
    neutral: (s = 18) =>
      `<svg viewBox="0 0 20 20" width="${s}" height="${s}" aria-hidden="true"><circle cx="10" cy="10" r="8.75" fill="none" stroke="#CFC6B8" stroke-width="1.5"/><path d="M6.5 10h7" stroke="#8C847A" stroke-width="1.6" stroke-linecap="round"/></svg>`,
    seal:
      '<svg viewBox="0 0 40 40" width="44" height="44" aria-hidden="true"><circle cx="20" cy="20" r="18" fill="#2E7650"/><circle cx="20" cy="20" r="14.5" fill="none" stroke="#FCFBF8" stroke-opacity=".45" stroke-width="1"/><path d="M13.5 20.5l4.5 4.5 8.5-9.5" fill="none" stroke="#FCFBF8" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  };

  const byId = (id) =>
    [...data.one_skill_away, ...data.not_proven, ...data.new_to_rh].find((c) => c.candidate_id === id);

  // ---------- The order ----------
  function renderOrder() {
    const o = data.order;
    $("#job-title").textContent = o.title;
    $("#job-details").textContent = [o.terms, o.location, o.rate].join(" · ");
    $("#must").innerHTML = o.must_know
      .map((s) => {
        const note = o.skill_notes?.[s];
        return `<li${note ? ' class="new"' : ""} title="${esc(note || "")}">${esc(s)}</li>`;
      })
      .join("");
    renderStatus();
  }

  function renderStatus() {
    const filled = Boolean(state.certified);
    $("#status").dataset.state = filled ? "filled" : "risk";
    $("#status-text").textContent = filled ? "Filled" : data.status;
  }

  // ---------- Left column ----------
  function osaCard(c) {
    const s = c.summary;
    const label = c.readiness.label;
    const cert = state.certified && state.certified.candidate_id === c.candidate_id
      ? `<span class="cert-mark">${ICON.check(16)}Certified</span>` : "";
    return `
      <li class="card osa" data-id="${c.candidate_id}" tabindex="0" role="button" aria-label="Open ${esc(c.name)}">
        <div class="card-head">
          <div>
            <div class="name">${esc(c.name)}${cert}</div>
            <div class="sub">${esc(c.title)} · ${c.years_experience} years</div>
          </div>
        </div>
        <p class="facts">Rated <b>${s.avg_rating}/5</b> · ${plural(s.extensions, "extension")} · ${plural(s.rehire_requests, "rehire request")} · ${plural(s.early_exits, "early exit")}</p>
        <div class="gap-line">Has <b>${c.has} of ${c.of}</b> skills · missing <span class="chip-missing">${esc(c.missing[0])}</span></div>
        <div class="ready"><span class="ready-label ${label.toLowerCase()}">${esc(label)}</span><span>${esc(c.readiness_reason)}</span></div>
        ${c.evidence ? `<p class="evidence">${esc(c.evidence.line)}</p>` : ""}
      </li>`;
  }

  function quietCard(c, lines) {
    return `<li class="card quiet"><div class="name">${esc(c.name)}</div>${lines}</li>`;
  }

  function renderLeft() {
    $("#proven-count").textContent = data.proven.length;
    $("#osa-list").innerHTML = state.on ? data.one_skill_away.map(osaCard).join("") : "";
    $("#not-proven").innerHTML = data.not_proven
      .map((c) => quietCard(c, `
        <p class="sub">${esc(c.title)} · ${c.years_experience} years · ${c.missing.length ? `has ${c.has} of ${c.of} skills` : `claims all ${c.of} skills on her résumé`}</p>
        <p class="facts">${esc(c.reason)}</p>`))
      .join("");
    $("#new-rh").innerHTML = data.new_to_rh
      .map((c) => quietCard(c, `
        <p class="sub">${esc(c.title)} · ${c.years_experience} years · has ${c.has} of ${c.of} skills, missing ${esc(c.missing.join(", "))}</p>
        <p class="note">${esc(c.note)}</p>`))
      .join("");
    document.querySelectorAll(".card.osa").forEach((el) => {
      el.addEventListener("click", () => select(el.dataset.id));
      el.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(el.dataset.id); }
      });
    });
  }

  // ---------- Right panel ----------
  function stepsHTML() {
    const at = { profile: 0, sample: 0, later: 2, certified: 3 }[state.stage] ?? 0;
    const done = (i) => i < at || (i === 0 && state.graded) || (i === 1 && state.courseCompleted);
    return `<ol class="steps">${STEPS.map((s, i) =>
      `<li class="${done(i) ? "done" : i === at ? "now" : ""}">${done(i) ? ICON.check(14) : ""}${s}</li>`).join("")}</ol>`;
  }

  function head(c) {
    return `<div class="p-head"><div><div class="p-name">${esc(c.name)}</div>
      <div class="sub">${esc(c.title)} · ${c.years_experience} years</div></div>${stepsHTML()}</div>`;
  }

  function profileHTML(c, detail) {
    const s = c.summary;
    const must = data.order.must_know;
    const had = (detail?.skills || []).filter((k) => must.includes(k.skill));
    return `${head(c)}
      <div class="stats">
        <div class="stat"><div class="stat-num">${s.avg_rating}/5</div><div class="stat-label">avg client rating</div></div>
        <div class="stat"><div class="stat-num">${s.extensions}</div><div class="stat-label">extensions</div></div>
        <div class="stat"><div class="stat-num">${s.rehire_requests}</div><div class="stat-label">rehire requests</div></div>
        <div class="stat"><div class="stat-num">${s.early_exits}</div><div class="stat-label">early exits</div></div>
      </div>
      <div class="gap-box">
        <div class="block-label">Has ${c.has} of ${c.of} must-know skills (from her résumé)</div>
        <ul class="skills-had">${had.map((k) => `<li title="${esc(k.line)}">${ICON.check(14)}${esc(k.skill)}</li>`).join("")}</ul>
        <div class="gap-line">Missing <span class="chip-missing">${esc(c.missing[0])}</span>
          <span class="sub">${esc(data.order.skill_notes?.[c.missing[0]] || "")}</span></div>
      </div>
      <div class="ready"><span class="ready-label ${c.readiness.label.toLowerCase()}">${esc(c.readiness.label)}</span><span>${esc(c.readiness_reason)}</span></div>
      ${c.evidence ? `<p class="evidence">${esc(c.evidence.line)}</p>` : ""}
      <div class="actions near"><button class="btn" id="test-gap">Test the gap</button>
        <span class="hint">An AI-generated work sample on ${esc(c.missing[0])}</span></div>`;
  }

  const COLS = [
    ["line", "#"], ["gl_entry", "GL entry"], ["description", "Description"], ["gl_amount", "GL amount"],
    ["matched_to", "Matched to"], ["matched_amount", "Matched amount"],
  ];

  function tableHTML(task, marks) {
    const byLine = Object.fromEntries((marks || []).map((m) => [m.line, m]));
    const cls = { line: "ref", gl_entry: "ref", matched_to: "ref", gl_amount: "num", matched_amount: "num", description: "desc" };
    const rows = task.rows.map((r) => {
      const m = byLine[r.line];
      const mark = !m ? "" : m.status === "found"
        ? `<span class="mark-in">${ICON.check(16)}Found</span>`
        : `<span class="mark-in">${ICON.warn(15)}Missed · week ${m.week}</span>`;
      const cell = (k) => {
        const cur = { gl_amount: r.gl_currency, matched_amount: r.matched_currency }[k];
        return cur ? `${esc(r[k])} <span class="cur">${esc(cur)}</span>` : esc(r[k]);
      };
      return `<tr class="${m ? m.status : ""}">${COLS.map(([k]) => `<td class="${cls[k]}">${cell(k)}</td>`).join("")}<td class="mark">${mark}</td></tr>`;
    }).join("");
    return `<div class="table-wrap"><table>
      <thead><tr>${COLS.map(([, h]) => `<th>${h}</th>`).join("")}<th></th></tr></thead>
      <tbody>${rows}</tbody></table></div>`;
  }

  function courseHTML(c, missedWeek) {
    const course = c.course;
    const topics = course.week_topics.split(";").map((t) => t.trim());
    const week = topics.find((t) => t.startsWith(`Week ${missedWeek}`)) || topics[0];
    return `<div class="course">
      <div><div class="meta-label">Recommended course</div><div class="course-name">${esc(course.course)}</div></div>
      <div class="course-meta">${course.weeks} weeks · $${course.cost_usd}</div>
      <div class="course-week">Covers what she missed: <mark>${esc(week)}</mark></div>
    </div>`;
  }

  function sampleHTML(c, task, grade) {
    const result = grade && state.graded ? grade.result : null;
    const missed = result?.missed?.[0];
    return `${head(c)}
      <div><div class="ws-title">Work sample · ${esc(task.skill)}</div>
        <div class="ws-sub">${esc(task.instructions.replace(/\.?$/, "."))} Every row was auto-matched in SAP.</div></div>
      ${tableHTML(task, result ? grade.marks : null)}
      ${grade ? `<details class="answer"><summary>Danielle's answer (submitted)</summary><p>${esc(grade.answer)}</p></details>` : ""}
      ${result
        ? `<div class="result"><b>${result.score} of ${result.out_of}</b><span>${esc(result.summary.replace(/^\d+ of \d+\.\s*/, ""))}</span></div>
           ${courseHTML(c, missed ? missed.week : 1)}
           <div class="actions"><button class="btn ghost" id="skip">Demo: skip ahead two weeks</button></div>`
        : `<p class="grading">Grading her answer against the answer key…</p>`}`;
  }

  function laterHTML(c, grade, retest) {
    const r = grade.result;
    const missed = r.missed[0];
    const certified = state.certified;
    return `${head(c)}
      <p class="sub">Rated ${c.summary.avg_rating}/5 · ${plural(c.summary.early_exits, "early exit")} · record bar met</p>
      <div class="ticks">
        <div class="tick">${ICON.solid()}<div>Work sample: ${r.score} of ${r.out_of}
          <small>Missed the ${esc(missed.kind)}, covered in week ${missed.week} of the course.</small></div></div>
        <div class="tick">${ICON.solid()}<div>Course complete · retest passed: ${esc(missed.kind)}
          <small>${esc(c.course.course)}, ${c.course.weeks} weeks · retest ${retest.result.score} of ${retest.result.out_of}</small></div></div>
      </div>
      <div class="ws-sub">Retest on what she missed: ${esc(retest.task.instructions.replace(/\.?$/, "."))}</div>
      ${tableHTML(retest.task, retest.marks)}
      <div class="actions">${certified
        ? `<div class="badge">${ICON.seal}<div><div class="badge-title">${esc(certified.badge)}</div>
             <div class="badge-sub">${esc(c.name)} · ${esc(c.course.skill)} · ${new Date().toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}</div></div></div>`
        : `<button class="btn" id="certify">Certify</button><span class="hint" id="certify-note">Record, work sample, course and retest are rechecked by the server</span>`}</div>`;
  }

  async function renderPanel() {
    const panel = $("#panel");
    const c = state.selected && byId(state.selected);
    if (!c || state.stage === "idle") {
      panel.className = "panel empty";
      panel.innerHTML = state.on
        ? "<p>Select a contractor.</p>"
        : "<p>No proven match has all 6 skills.<br>Turn on <b>One skill away</b> to look one skill short.</p>";
      return;
    }
    panel.className = "panel";
    if (state.stage === "profile") {
      panel.innerHTML = profileHTML(c, await get(`/candidate/${c.candidate_id}`));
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
    $("#proven-note").hidden = on;
    if (on && data.one_skill_away.length) {
      state.selected = data.one_skill_away[0].candidate_id;
      state.stage = "profile";
    } else {
      Object.assign(state, { selected: null, stage: "idle", graded: false, courseCompleted: false, certified: null });
    }
    renderStatus();
    renderLeft();
    renderPanel();
  }

  function select(id) {
    if (state.selected === id) return;
    Object.assign(state, { selected: id, stage: "profile", graded: false, courseCompleted: false, certified: null });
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
    const caption = $("#caption");
    caption.hidden = false;
    await wait(700);
    state.courseCompleted = true;   // demo control: the course is done two weeks later
    state.stage = "later";
    await renderPanel();
    await wait(900);
    caption.hidden = true;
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
    renderStatus();
    renderLeft();
    renderPanel();
  }

  $("#osa-toggle").addEventListener("click", () => setToggle(!state.on));
  renderOrder();
  renderLeft();
  renderPanel();
})();
