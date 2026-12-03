// Work Record — page logic. Rankings, records and certification all come from the server.
(() => {
  const data = JSON.parse(document.getElementById("page-data").textContent);
  const rankings = {};          // "0" (résumé) / "1" (work record) -> /rank response
  const details = {};           // candidate_id -> /candidate response
  const certified = new Set();  // candidate ids certified in this session
  let recordOn = false;
  let selected = null;

  const $ = (sel, root = document) => root.querySelector(sel);
  const esc = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[ch]);
  const plural = (n, one, many) => `${n} ${n === 1 ? one : many || one + "s"}`;
  const getJSON = async (url, opts) => {
    const res = await fetch(url, opts);
    return { ok: res.ok, body: await res.json() };
  };

  // ---------- Icons ----------
  const ICON = {
    check: (s = 20) =>
      `<svg viewBox="0 0 20 20" width="${s}" height="${s}" aria-hidden="true"><circle cx="10" cy="10" r="9.5" fill="#E4EFE7"/><path d="M6 10.4l2.6 2.6L14 7.4" fill="none" stroke="#2E7650" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    warn: (s = 20) =>
      `<svg viewBox="0 0 20 20" width="${s}" height="${s}" aria-hidden="true"><path d="M10 1.8L19 17.5H1z" fill="#B8341E" stroke="#B8341E" stroke-width="1.2" stroke-linejoin="round"/><path d="M10 7.5v4.6" stroke="#fff" stroke-width="1.9" stroke-linecap="round"/><circle cx="10" cy="14.6" r="1.1" fill="#fff"/></svg>`,
    neutral: (s = 20) =>
      `<svg viewBox="0 0 20 20" width="${s}" height="${s}" aria-hidden="true"><circle cx="10" cy="10" r="8.75" fill="none" stroke="#CFC6B8" stroke-width="1.5"/><path d="M6.5 10h7" stroke="#8C847A" stroke-width="1.6" stroke-linecap="round"/></svg>`,
    doc:
      '<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true"><path d="M5 2.75h6.5L15.25 6.5v10.75H5z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="M11.5 2.75V6.5h3.75M7.5 10h5M7.5 13h5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>',
    seal:
      '<svg viewBox="0 0 40 40" width="40" height="40" aria-hidden="true"><circle cx="20" cy="20" r="18" fill="#2E7650"/><circle cx="20" cy="20" r="14.5" fill="none" stroke="#FCFBF8" stroke-opacity=".45" stroke-width="1"/><path d="M13.5 20.5l4.5 4.5 8.5-9.5" fill="none" stroke="#FCFBF8" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  };

  // ---------- Job order ----------
  function renderJob() {
    $("#job-title").textContent = data.job.title;
    $("#job-details").textContent = data.job.details.join(" · ");
    $("#job-terms").innerHTML = data.job.terms.map((t) => `<li>${esc(t)}</li>`).join("");
  }

  // ---------- Ranking ----------
  const isWeak = (r) => r.ended_early || r.client_rating < 3.5;
  // Weakest placement first, so the row that contradicts the résumé leads.
  const byWeakness = (a, b) => isWeak(b) - isWeak(a) || a.client_rating - b.client_rating;

  function rowBody(e) {
    if (!recordOn) {
      const terms = e.matched.map((t) => `<span class="term">${esc(t)}</span>`)
        .concat(e.missing.map((t) => `<span class="term missing">${esc(t)}</span>`));
      return `<div class="row-body"><p class="reason">${esc(e.reasons[0])}</p><div class="terms">${terms.join("")}</div></div>`;
    }
    const ev = [...e.evidence].sort(byWeakness).map((r) => {
      const weak = isWeak(r);
      return `<div class="ev ${weak ? "weak" : ""}">${weak ? ICON.warn() : ICON.check()}
        <span class="ev-client">${esc(r.client)}</span><span class="ev-record">${esc(r.record)}</span></div>`;
    });
    return `<div class="row-body"><p class="reason">${esc(e.reasons.join(" · "))}</p><div class="evidence">${ev.join("")}</div></div>`;
  }

  function rowHTML(e) {
    const score = recordOn ? e.score.toFixed(1) : e.score;
    const unit = recordOn ? "record score" : `of ${data.job.terms.length} terms`;
    const mark = certified.has(e.candidate_id) ? `<span class="cert-mark">${ICON.check(16)}Certified</span>` : "";
    return `<li class="row" tabindex="0" data-id="${e.candidate_id}" aria-selected="${e.candidate_id === selected}">
      <div class="row-main">
        <span class="rank-num">${e.rank}</span>
        <div><div class="row-name">${esc(e.name)}${mark}</div><div class="row-title">${esc(e.title)} · ${e.years_experience} years</div></div>
        <div class="row-score"><div class="score-num">${score}</div><div class="score-unit">${unit}</div></div>
      </div>
      ${rowBody(e)}
    </li>`;
  }

  function renderRanking(animate = false) {
    const list = $("#rank-list");
    const before = {};
    if (animate) list.querySelectorAll(".row").forEach((r) => (before[r.dataset.id] = r.getBoundingClientRect().top));

    const result = rankings[recordOn ? "1" : "0"];
    $("#rank-title").textContent = recordOn ? "Ranked by work record" : "Ranked by résumé";
    $("#rank-sub").textContent = recordOn
      ? "Client rating + extensions + rehire requests − early exits"
      : "Job-order terms found on the résumé";
    list.innerHTML = result.ranked.map(rowHTML).join("");
    $("#new-list").innerHTML = result.new_to_rh.map(newRowHTML).join("");

    if (!animate) return;
    // FLIP: start each row where it was, then let it slide to its new place.
    list.querySelectorAll(".row").forEach((r) => {
      const dy = (before[r.dataset.id] ?? r.getBoundingClientRect().top) - r.getBoundingClientRect().top;
      if (!dy) return;
      r.style.transition = "none";
      r.style.transform = `translateY(${dy}px)`;
      r.style.zIndex = dy > 0 ? "2" : "1";
      requestAnimationFrame(() => requestAnimationFrame(() => {
        r.style.transition = "transform .7s cubic-bezier(.2, .8, .2, 1)";
        r.style.transform = "";
      }));
      r.addEventListener("transitionend", () => { r.style.transition = ""; r.style.zIndex = ""; }, { once: true });
    });
  }

  function newRowHTML(c) {
    const est = c.estimate;
    return `<li class="new-row" tabindex="0" data-id="${c.candidate_id}" aria-selected="${c.candidate_id === selected}">
      <div><div class="row-name">${esc(c.name)}</div><div class="row-title">${esc(c.title)} · ${c.years_experience} years</div></div>
      <div class="est"><div class="est-label">${esc(est.label)}</div>
        <div class="est-level">${esc(est.level || "Not available")} retention</div>
        <div class="est-basis">${esc(est.basis)}</div></div>
    </li>`;
  }

  async function loadRanking(on) {
    const key = on ? "1" : "0";
    if (!rankings[key]) rankings[key] = (await getJSON(`/rank?record=${key}`)).body;
    rankings[key].ranked.forEach((e) => e.certified && certified.add(e.candidate_id));
    return rankings[key];
  }

  async function setRecord(on) {
    const toggle = $("#record-toggle");
    toggle.setAttribute("aria-checked", String(on));
    await loadRanking(on);
    recordOn = on;
    setTimeout(() => renderRanking(true), 180); // let the switch land first
  }

  // ---------- Detail ----------
  const STATUS = {
    "matches record": { cls: "matches", icon: ICON.check, label: "Matches record" },
    "weaker than claimed": { cls: "weaker", icon: ICON.warn, label: "Weaker than claimed" },
    "no record": { cls: "none", icon: ICON.neutral, label: "Not a Robert Half placement" },
  };

  function claimHTML(c) {
    const s = STATUS[c.status];
    let status = s.label;
    if (c.status === "matches record") {
      const ratings = c.rows.map((r) => `${r.client_rating}/5`).join(", ");
      status += ` · rated ${ratings}`;
    }
    // Only a claim the record contradicts shows the record line; the rest stay quiet.
    const record = c.status === "weaker than claimed" ? `<div class="claim-record">${esc(c.record)}</div>` : "";
    // A job outside Robert Half has nothing to compare, so it stays one quiet line.
    const text = c.status === "no record" ? "" : `<div class="claim-text">“${esc(c.claim)}”</div>`;
    return `<li class="claim ${s.cls}">${s.icon(20)}<div>
      <div class="claim-top"><span class="claim-where">${esc(c.company)}</span><span class="claim-status">${esc(status)}</span></div>
      ${text}${record}</div></li>`;
  }

  function actionHTML(d) {
    if (certified.has(d.candidate_id)) {
      const day = new Date().toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
      return `<div class="badge">${ICON.seal}<div><div class="badge-title">Robert Half Certified</div>
        <div class="badge-sub">${esc(d.name)} · ${esc(day)}</div></div></div>`;
    }
    const note = d.certifiable ? "" : `<p class="certify-note">${esc(d.certify_reason)}</p>`;
    return `<button class="btn btn-primary certify" id="certify-btn" ${d.certifiable ? "" : "disabled"}>Certify candidate</button>${note}`;
  }

  function renderDetail() {
    const el = $("#detail");
    const d = details[selected];
    if (!d) {
      el.className = "detail empty";
      el.innerHTML = "<p>Select a candidate to compare their résumé<br>with their Robert Half work record.</p>";
      return;
    }
    el.className = "detail";
    let body;
    if (d.work_record) {
      const s = d.work_record.summary;
      body = `
        <div class="stats">
          <div class="stat"><div class="stat-num">${s.avg_rating}/5</div><div class="stat-label">avg rating</div></div>
          <div class="stat"><div class="stat-num">${s.extensions}</div><div class="stat-label">${s.extensions === 1 ? "extension" : "extensions"}</div></div>
          <div class="stat"><div class="stat-num">${s.rehire_requests}</div><div class="stat-label">rehire requests</div></div>
          <div class="stat"><div class="stat-num ${s.early_exits ? "bad" : ""}">${s.early_exits}</div><div class="stat-label">early exits</div></div>
        </div>
        <div><h3 class="d-section-title">Résumé vs. work record</h3>
          <ul class="claims">${d.claims_vs_record.map(claimHTML).join("")}</ul></div>`;
    } else {
      const e = d.estimate;
      body = `
        <div class="estimate"><div class="est-label">${esc(e.label)}</div>
          <div class="est-level lvl-${(e.level || "").toLowerCase()}">${esc(e.level || "Not available")} retention</div>
          <div class="est-basis">${esc(e.basis)}</div></div>
        <p class="note">${esc(d.name.split(" ")[0])} has no Robert Half work record yet, so there is nothing to rank or certify against.</p>`;
    }
    el.innerHTML = `
      <div class="d-head">
        <div><h2 class="d-name">${esc(d.name)}</h2>
          <div class="d-meta">${esc(d.title)} · ${d.years_experience} years · ${esc(d.location)}</div></div>
        <button class="btn btn-ghost" id="resume-btn">${ICON.doc}View résumé</button>
      </div>
      ${body}
      <div class="d-action">${actionHTML(d)}</div>`;
  }

  async function select(id) {
    selected = id;
    document.querySelectorAll(".row, .new-row").forEach((r) => r.setAttribute("aria-selected", String(r.dataset.id === id)));
    if (!details[id]) details[id] = (await getJSON(`/candidate/${encodeURIComponent(id)}`)).body;
    if (details[id].certified) certified.add(id);
    if (selected === id) renderDetail();
  }

  async function certify() {
    const id = selected;
    const btn = $("#certify-btn");
    if (btn) btn.disabled = true;
    const { ok, body } = await getJSON(`/certify/${encodeURIComponent(id)}`, { method: "POST" });
    if (ok && body.certified) {
      certified.add(id);
      details[id].certified = true;
    } else {
      details[id].certifiable = false;
      details[id].certify_reason = body.reason;
    }
    renderDetail();
    renderRanking(false);
  }

  // ---------- Résumé drawer ----------
  function resumeHTML(text) {
    const lines = text.split(/\r?\n/);
    const out = [`<h1>${esc(lines[0])}</h1>`, `<div class="contact">${esc(lines[1] || "")}</div>`];
    let para = [];
    let list = null;
    const flushPara = () => { if (para.length) out.push(`<p>${esc(para.join(" "))}</p>`); para = []; };
    const flushList = () => { if (list) out.push(`<ul>${list.map((i) => `<li>${esc(i)}</li>`).join("")}</ul>`); list = null; };
    for (const raw of lines.slice(2)) {
      const line = raw.trim();
      if (!line) { flushPara(); flushList(); continue; }
      if (/^[A-Z][A-Z &/]+$/.test(line)) { flushPara(); flushList(); out.push(`<h2>${esc(line)}</h2>`); continue; }
      if (line.startsWith("- ")) { flushPara(); (list ||= []).push(line.slice(2)); continue; }
      if (list && /^\s{2,}/.test(raw)) { list[list.length - 1] += " " + line; continue; }
      if (line.includes(" | ")) {
        flushPara(); flushList();
        const [title, where, years] = line.split(" | ");
        out.push(`<div class="r-job"><span><b>${esc(title)}</b> · <span class="r-where">${esc(where)}</span></span><span class="r-years">${esc(years || "")}</span></div>`);
        continue;
      }
      para.push(line);
    }
    flushPara(); flushList();
    return out.join("");
  }

  function openDrawer() {
    $("#resume").innerHTML = resumeHTML(details[selected].resume);
    $("#resume").scrollTop = 0;
    const scrim = $("#scrim");
    scrim.hidden = false;
    requestAnimationFrame(() => scrim.classList.add("open"));
    $("#drawer").classList.add("open");
    $("#drawer").setAttribute("aria-hidden", "false");
    $("#drawer-close").focus();
  }

  function closeDrawer() {
    $("#scrim").classList.remove("open");
    $("#drawer").classList.remove("open");
    $("#drawer").setAttribute("aria-hidden", "true");
    setTimeout(() => ($("#scrim").hidden = true), 250);
  }

  // ---------- Wiring ----------
  document.addEventListener("click", (e) => {
    if (e.target.closest("#record-toggle")) return setRecord(!recordOn);
    const row = e.target.closest(".row, .new-row");
    if (row) return select(row.dataset.id);
    if (e.target.closest("#certify-btn")) return certify();
    if (e.target.closest("#resume-btn")) return openDrawer();
    if (e.target.closest("#drawer-close") || e.target.id === "scrim") return closeDrawer();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") return closeDrawer();
    const row = e.target.closest?.(".row, .new-row");
    if (row && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); select(row.dataset.id); }
  });

  renderJob();
  renderDetail();
  loadRanking(false).then(() => renderRanking(false));
})();
