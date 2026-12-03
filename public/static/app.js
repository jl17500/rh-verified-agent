// Verified Agent — page logic. All verdicts come from POST /verify/<candidate>.
(() => {
  const data = JSON.parse(document.getElementById("page-data").textContent);
  const byKey = Object.fromEntries(data.candidates.map((c) => [c.key, c]));
  const state = Object.fromEntries(
    data.candidates.map((c) => [c.key, { result: null, revealed: false, certified: null, busy: false }])
  );
  let selected = data.default;
  let revealRun = 0; // bumps to cancel an in-progress reveal
  const STEP_MS = 450;

  const $ = (sel, root = document) => root.querySelector(sel);
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const esc = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[ch]);
  const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

  // ---------- Icons ----------
  const ICON = {
    pending:
      '<svg viewBox="0 0 32 32" aria-label="Not checked yet"><circle cx="16" cy="16" r="14" fill="#FCFBF8" stroke="#CFC6B8" stroke-width="2" stroke-dasharray="3.2 3.2"/></svg>',
    pass:
      '<svg viewBox="0 0 32 32" aria-label="Verified"><circle cx="16" cy="16" r="15" fill="#E4EFE7"/><path d="M10 16.5l4 4 8-9" fill="none" stroke="#2E7650" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    flag:
      '<svg viewBox="0 0 32 32" aria-label="Red flag"><circle cx="16" cy="16" r="15" fill="#C0341D"/><path d="M12 23.5V9" stroke="#fff" stroke-width="2" stroke-linecap="round"/><path d="M12 9.5h9.5l-2.2 3.6 2.2 3.6H12z" fill="#fff"/></svg>',
    warn:
      '<svg viewBox="0 0 32 32" aria-label="No record"><circle cx="16" cy="16" r="15" fill="#F6EAD3"/><path d="M16 9.5v8" stroke="#9C6410" stroke-width="2.4" stroke-linecap="round"/><circle cx="16" cy="22.2" r="1.6" fill="#9C6410"/></svg>',
    doc:
      '<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true"><path d="M5 2.75h6.5L15.25 6.5v10.75H5z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="M11.5 2.75V6.5h3.75M7.5 10h5M7.5 13h5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>',
    seal:
      '<svg viewBox="0 0 40 40" width="40" height="40" aria-hidden="true"><circle cx="20" cy="20" r="18" fill="#2E7650"/><circle cx="20" cy="20" r="14.5" fill="none" stroke="#FCFBF8" stroke-opacity=".45" stroke-width="1"/><path d="M13.5 20.5l4.5 4.5 8.5-9.5" fill="none" stroke="#FCFBF8" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  };
  ICON.none = ICON.pending;
  const smallWarn = ICON.warn.replace("<svg ", '<svg width="16" height="16" ');

  // ---------- Rail ----------
  function renderJob() {
    $("#job-title").textContent = data.job.title;
    $("#job-terms").textContent = data.job.terms.join(" · ");
    $("#job-must").textContent = data.job.must || "";
  }

  function pill(key) {
    const s = state[key];
    if (!s.revealed) return '<span class="pill">Not verified</span>';
    const flags = s.result.summary.flags;
    return flags
      ? `<span class="pill flag">${plural(flags, "flag", "flags")}</span>`
      : '<span class="pill pass">Verified</span>';
  }

  function renderRail() {
    $("#cand-list").innerHTML = data.candidates
      .map(
        (c) => `<li><button class="cand" data-key="${c.key}" aria-current="${c.key === selected}">
          <span><span class="cand-name">${esc(c.name)}</span><br><span class="cand-title">${esc(c.title)}</span></span>
          ${pill(c.key)}</button></li>`
      )
      .join("");
  }

  // ---------- Main ----------
  function nodeHTML(node, resolved, animate = false) {
    const status = resolved ? node.status : "pending";
    const cls = ["node", resolved ? "resolved" : "", animate ? "animate" : ""].join(" ");
    let body = "";
    if (!resolved) {
      if (node.skills.length) body = `<div class="node-skills">Claims ${esc(node.skills.join(", "))}</div>`;
    } else {
      body = node.lines
        .map((l) =>
          l.status === "flag"
            ? `<div class="claim flag"><span class="text">${esc(l.text)}</span><span class="record">${esc(l.record)}</span></div>`
            : `<div class="claim pass">${esc(l.text)}</div>`
        )
        .join("");
      if (!node.lines.length && node.no_record.length) body = '<div class="node-skills">No records to check</div>';
    }
    return `<li class="${cls}">
      <span class="node-icon">${ICON[status] || ICON.pending}</span>
      <div class="node-head"><span class="node-title">${esc(node.title)}</span><span class="node-span">${esc(node.span)}</span></div>
      <div class="node-role">${esc(node.role)}</div>
      ${body}</li>`;
  }

  function summaryHTML(s, animate) {
    if (!s.revealed) return '<div class="summary">Not verified yet</div>';
    const { flags, passed, checked } = s.result.summary;
    const anim = animate ? " reveal" : "";
    return flags
      ? `<div class="summary flag${anim}">${plural(flags, "red flag", "red flags")}</div>`
      : `<div class="summary pass${anim}">${passed}/${checked} claims verified</div>`;
  }

  function noRecordHTML(s) {
    if (!s.revealed) return "";
    const { no_record: items, no_record_label: label } = s.result.summary;
    if (!items.length) return "";
    const unique = [...new Set(items)];
    return `<div class="no-record" title="${esc(unique.join(", "))}">${smallWarn}<span>${plural(items.length, "claim", "claims")} ${esc(label)}</span></div>`;
  }

  function sideHTML(key) {
    const s = state[key];
    let retention = "";
    if (!s.revealed) {
      retention = '<div class="retention placeholder">Retention appears after verification.</div>';
    } else if (s.result.retention) {
      const r = s.result.retention;
      retention = `<div class="retention">
        <div class="ret-label">Likely to stay</div>
        <div class="ret-level ${r.level.toLowerCase()}">${esc(r.level)}</div>
        <div class="ret-reason">${esc(r.reason)}</div>
        <div class="ret-history"><div class="meta-label">Robert Half history</div>
          <div class="ret-evidence">${esc(r.evidence)}</div></div></div>`;
    }

    let action;
    if (s.certified) {
      const day = s.certified.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
      action = `<div class="badge">${ICON.seal}<div><div class="badge-title">Robert Half Verified</div>
        <div class="badge-sub">Certified ${esc(day)}</div></div></div>`;
    } else {
      const blocked = s.revealed && !s.result.certifiable;
      const disabled = !s.revealed || blocked || s.busy;
      action = `<button class="btn btn-primary certify" id="certify-btn" ${disabled ? "disabled" : ""}>Certify candidate</button>`;
      if (blocked) action += '<div class="certify-note">Red flags must be resolved before certifying.</div>';
      else if (!s.revealed) action += '<div class="certify-note">Available once verification passes.</div>';
    }
    return `<div class="side">${retention}${action}</div>`;
  }

  function renderMain({ animateSummary = false } = {}) {
    const c = byKey[selected];
    const s = state[selected];
    const nodes = s.revealed ? s.result.nodes : c.nodes;
    $("#main").innerHTML = `
      <header class="profile-head">
        <div>
          <h1 class="profile-name">${esc(c.name)}</h1>
          <div class="profile-meta">${esc(c.title)}<span class="dot">·</span>${c.years} years experience<span class="dot">·</span>${esc(c.location)}</div>
        </div>
        <button class="btn btn-ghost" id="resume-btn">${ICON.doc}View résumé</button>
      </header>
      <div class="content">
        <section aria-label="Verification">
          <div class="section-head">
            <div><h2 class="section-title">Verification</h2>${summaryHTML(s, animateSummary)}</div>
            <button class="btn btn-primary" id="verify-btn" ${s.busy ? "disabled" : ""}>
              ${s.busy ? "Verifying…" : s.revealed ? "Verify again" : "Verify"}</button>
          </div>
          <div class="timeline"><span class="track" aria-hidden="true"></span><span class="progress" aria-hidden="true"></span>
            <ol>${nodes.map((n) => nodeHTML(n, s.revealed)).join("")}</ol>
          </div>
          ${noRecordHTML(s)}
        </section>
        ${sideHTML(selected)}
      </div>`;
    sizeTrack();
    if (s.revealed) setProgress(nodes.length - 1, false);
  }

  function sizeTrack() {
    const nodes = document.querySelectorAll(".timeline .node");
    const track = $(".timeline .track");
    if (track && nodes.length) track.style.height = `${nodes[nodes.length - 1].offsetTop}px`;
  }

  function setProgress(index, animate = true) {
    const bar = $(".timeline .progress");
    const node = document.querySelectorAll(".timeline .node")[index];
    if (!bar || !node) return;
    if (!animate) bar.style.transition = "none";
    bar.style.height = `${Math.max(0, node.offsetTop)}px`;
    if (!animate) requestAnimationFrame(() => (bar.style.transition = ""));
  }

  // ---------- Actions ----------
  async function runVerify(key) {
    const s = state[key];
    const run = ++revealRun;
    s.busy = true;
    s.revealed = false;
    s.certified = null;
    renderRail();
    renderMain();

    const res = await fetch(`/verify/${key}`, { method: "POST" });
    if (!res.ok) {
      s.busy = false;
      renderMain();
      alert("Verification failed. Check the server log.");
      return;
    }
    s.result = await res.json();

    if (key === selected) {
      for (let i = 0; i < s.result.nodes.length; i++) {
        await sleep(STEP_MS);
        if (run !== revealRun || key !== selected) break;
        const li = document.querySelectorAll(".timeline .node")[i];
        if (!li) break;
        li.outerHTML = nodeHTML(s.result.nodes[i], true, true);
        sizeTrack();
        setProgress(i);
      }
      if (run === revealRun && key === selected) await sleep(STEP_MS);
    }
    if (run !== revealRun && s.revealed) return; // a newer run already finished this one
    s.busy = false;
    s.revealed = true;
    renderRail();
    if (key === selected) renderMain({ animateSummary: true });
  }

  function select(key) {
    if (key === selected) return;
    const prev = state[selected];
    if (prev.busy && prev.result) {
      // Leaving mid-reveal: finish it instantly so nothing is lost.
      revealRun++;
      prev.busy = false;
      prev.revealed = true;
    }
    selected = key;
    renderRail();
    renderMain();
  }

  function certify() {
    const s = state[selected];
    if (!s.revealed || !s.result.certifiable) return;
    s.certified = new Date();
    renderMain();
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
    $("#resume").innerHTML = resumeHTML(byKey[selected].resume);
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
    const cand = e.target.closest(".cand");
    if (cand) return select(cand.dataset.key);
    if (e.target.closest("#verify-btn")) return runVerify(selected);
    if (e.target.closest("#certify-btn")) return certify();
    if (e.target.closest("#resume-btn")) return openDrawer();
    if (e.target.closest("#drawer-close") || e.target.id === "scrim") return closeDrawer();
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDrawer(); });

  renderJob();
  renderRail();
  renderMain();
})();
