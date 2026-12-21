// auditviz kit (written 2026-12-09): tooltips, pinned contest cards, d3 zoom with a reset
// button, shared by the SVG views. Needs d3 and common.js loaded first.
const Kit = (() => {
  const INITIAL_HASH = location.hash;
  const tipEl = document.createElement("div");
  tipEl.id = "kit-tip"; document.body.appendChild(tipEl);
  function tip(html, ev) {
    if (ev && (ev.pointerType === "touch" || (ev.sourceCapabilities && ev.sourceCapabilities.firesTouchEvents))) return;
    tipEl.innerHTML = html; tipEl.style.display = "block";
    const w = tipEl.offsetWidth, h = tipEl.offsetHeight;
    let x = ev.clientX + 16, y = ev.clientY + 12;
    if (x + w > innerWidth - 8) x = ev.clientX - w - 16;
    if (y + h > innerHeight - 8) y = Math.max(8, innerHeight - h - 8);
    tipEl.style.left = x + "px"; tipEl.style.top = y + "px";
  }
  function untip() { tipEl.style.display = "none"; }

  // ---- pinned cards ----
  const cards = []; let zTop = 1000, offset = 0;
  function pin(title, html, ev) {
    const card = document.createElement("div");
    card.className = "kit-card";
    card.innerHTML = `<div class="kit-card-head"><span>${title}</span><button title="close (Escape)">×</button></div><div class="kit-card-body">${html}</div>`;
    document.body.appendChild(card);
    const narrow = innerWidth < 700;
    const x0 = narrow ? 8 : ev ? ev.clientX + 20 : 80 + offset, y0 = narrow ? innerHeight * 0.38 + offset / 4 : ev ? ev.clientY - 20 : 80 + offset;
    offset = (offset + 24) % 200;
    card.style.left = Math.min(Math.max(8, x0), innerWidth - card.offsetWidth - 8) + "px";
    card.style.top = Math.min(Math.max(8, y0), innerHeight - card.offsetHeight - 8) + "px";
    card.style.zIndex = ++zTop;
    card.querySelector("button").onclick = () => close(card);
    card.addEventListener("mousedown", () => { card.style.zIndex = ++zTop; });
    const head = card.querySelector(".kit-card-head");
    head.addEventListener("pointerdown", (e) => {
      if (e.target.tagName === "BUTTON") return;
      const sx = e.clientX - card.offsetLeft, sy = e.clientY - card.offsetTop;
      const move = (m) => { card.style.left = (m.clientX - sx) + "px"; card.style.top = (m.clientY - sy) + "px"; };
      const up = () => { removeEventListener("pointermove", move); removeEventListener("pointerup", up); };
      addEventListener("pointermove", move); addEventListener("pointerup", up);
    });
    card.addEventListener("click", (e) => {
      const a = e.target.closest("[data-contest]"); if (!a) return;
      const [el, cid] = a.dataset.contest.split("|"); pinContest(el, +cid, e);
    });
    cards.push(card); untip();
    return card;
  }
  function close(card) { const i = cards.indexOf(card); if (i >= 0) cards.splice(i, 1); card.remove(); }
  addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    if (e.shiftKey) while (cards.length) close(cards[cards.length - 1]);
    else if (cards.length) close(cards.reduce((a, b) => (+a.style.zIndex > +b.style.zIndex ? a : b)));
  });

  // ---- contests ----
  const byKey = new Map(), groups = new Map();
  let LABELS = { scopes: {}, classes: {}, plans: {} };
  function setContests(list, labels) {
    if (labels) LABELS = labels;
    applyRule(list, RULE);
    for (const c of list) {
      byKey.set(c.election + "|" + c.cid, c);
      if (c.group >= 0) { const k = c.election + "|" + c.group; if (!groups.has(k)) groups.set(k, []); groups.get(k).push(c); }
    }
  }
  const get = (election, cid) => byKey.get(election + "|" + cid);
  function link(c, text) { return `<a class="kit-link" data-contest="${c.election}|${c.cid}">${esc(text || c.name)}</a>`; }
  function contestHTML(c) {
    const nd = c.needed || {}, cs = Object.entries(c.counties || {}).sort((a, b) => b[1] - a[1]);
    const ckeys = cs.length ? cs.map(([k, v]) => `${esc(k)} ${fmt(v)}`).join(", ") : (c.county_keys || []).map(esc).join(", ") + " (ballot cards by county not known)";
    const S = (c._s || c).plan_risk || {}, SN = (c._s || c).plan_counted || {}, N = c.plan_risk || {}, NN = c.plan_counted || {};
    const cell = (r, n) => r === undefined ? "n/a" : `${riskTxt(r)} <span class="muted">(${n.toFixed(1)})</span>`;
    const plans = (LABELS.planOrder || []).filter((p) => N[p] !== undefined)
      .map((p) => `<tr><td>${esc(LABELS.plans[p] || p)}</td><td colspan=2><b>${cell(N[p], NN[p])}</b></td></tr>`).join("");
    const mates = c.group >= 0 ? (groups.get(c.election + "|" + c.group) || []).filter((m) => m.cid !== c.cid) : [];
    const mateHTML = c.group < 0 ? "not in the simulation's card groups" : mates.length ? `${mates.length} other contest(s) on exactly the same ballot cards:<br>` + mates.slice(0, 25).map((m) => link(m)).join("<br>") + (mates.length > 25 ? `<br>and ${mates.length - 25} more` : "") : "alone on its ballot cards";
    return `<div class="muted">${esc(c.election)} · ${esc(LABELS.scopes[c.scope] || c.scope)} · ${esc(LABELS.classes[c.cls] || c.cls)}${c.contest_type === "irv" ? " · IRV" : ""}</div>
    <table class="tt">
    <tr><td>Ballot cards carrying it</td><td colspan=2>${fmt(c.cards)} (domain: ${fmt(c.domain)} ballot cards in its counties)</td></tr>
    <tr><td>Counties (${c.n_counties})</td><td colspan=2>${ckeys}</td></tr>
    <tr><td>Margin</td><td colspan=2>${fmt(c.margin_votes)} votes = ${pct(c.margin_vote_share)} of ${fmt(c.votes)} votes cast = ${pct(c.margin_share, 3)} of its ballot cards</td></tr>
    <tr><td>Ballot cards needed (no discrepancies)</td><td colspan=2>${fmt(nd["20"])} at 20% · ${fmt(nd["10"])} at 10% · ${fmt(nd["3"])} at 3% risk</td></tr>
    <tr><td>Targeted</td><td colspan=2>${c.targeted ? `yes, at a ${c.limit ? (100 * c.limit).toFixed(c.limit < 0.1 ? 1 : 0) + "%" : "10%"} risk limit` : "no"} (${RULE_NAMES[RULE]}: ${RULE_DEFS[RULE]})</td></tr>
    <tr><td>As audited</td><td colspan=2>measured risk ${riskTxt(c.real_risk)}${c.real_risk_raw > 1 ? ` (computed ${(100 * c.real_risk_raw).toFixed(0)}%, capped at 100%)` : ""}; <b>Examined:</b> ${fmt(c.real_contest_examined)} of the ${fmt(c.cards)} ballot cards carrying it; <b>Risk sample:</b> ${c.n_counties > 1 ? `${fmt(c.real_domain_examined)} ballot cards counted toward its risk: the cards examined in its counties, each county's share cut back to the lowest county's sampling rate. Cards there that don't carry the contest count too, as neutral, because its margin is spread over all those counties' cards.*<div class="muted">* Each county samples its own cards at its own rate, so the ${fmt(c.real_contest_examined)} examined cards are not a uniform sample of the contest. Counting each county's cards only up to the lowest county's rate gives a sample which is close to, but not strictly, uniform.</div>` : `all ${fmt(c.real_domain_examined)} ballot cards examined in its county, counted toward its risk; cards that don't carry the contest count as neutral`}</td></tr>
    ${plans ? `<tr><th>Simulated plan: mean risk (mean ballot cards counted)</th><th colspan=2>targeting ${RULE_NAMES[RULE]}</th></tr>${plans}` : `<tr><td>Simulated plans</td><td colspan=2>none (not a contested contest in the simulations)</td></tr>`}
    <tr><td>Contest group</td><td colspan=2>${mateHTML}</td></tr></table>`;
  }
  function pinContest(election, cid, ev) {
    const c = get(election, cid); if (!c) return;
    pin(esc(c.name), contestHTML(c), ev);
  }

  // ---- zoom ----
  function zoom(target, onZoom, extent = [1, 60]) {
    const z = d3.zoom().scaleExtent(extent).on("zoom", (e) => onZoom(e.transform));
    d3.select(target).call(z).on("dblclick.zoom", null);
    return { z, reset() { d3.select(target).transition().duration(450).call(z.transform, d3.zoomIdentity); } };
  }
  function resetButton(parent, zz, label = "reset zoom") {
    const b = document.createElement("button"); b.textContent = label; b.onclick = () => zz.reset();
    parent.appendChild(b); return b;
  }
  // page width for drawings: the window less a margin, at least 340 px
  function width(margin = 40, min = 340) { return Math.max(min, Math.min(document.documentElement.clientWidth, innerWidth) - margin); }
  const narrow = () => innerWidth < 700;
  // "#...&pin=2023-coordinated|3976" opens that contest's card on load (shareable links)
  function pinFromHash() {
    const p = new URLSearchParams(INITIAL_HASH.slice(1)).get("pin");
    if (!p) return;
    p.split(",").forEach((k, i) => { const [e, cid] = k.split("|"); const c = get(e, +cid); if (c) { const card = pin(esc(c.name), contestHTML(c)); if (!narrow()) { card.style.left = Math.max(8, innerWidth - 560 - 30 * i) + "px"; card.style.top = (140 + 30 * i) + "px"; } } });
  }
  // A targeting-rule menu (2026-12-09): applies the rule to `list` now and on every change.
  function ruleSelect(parent, list, onChange) {
    const wrap = d3.select(parent).append("label").attr("class", "kit-rule").text("Targeting rule ");
    const sel = wrap.append("select").attr("id", "rule");
    sel.attr("title", Object.keys(RULE_NAMES).map((k) => `${RULE_NAMES[k]}: ${RULE_DEFS[k]}`).join("\n"));
    sel.selectAll("option").data(["nr", "sl", "sf", "sw"]).join("option").attr("value", (d) => d).text((d) => RULE_NAMES[d]);
    if (!(RULE in RULE_NAMES)) RULE = "nr";
    sel.property("value", RULE);
    applyRule(list, RULE);
    sel.on("change", () => { applyRule(list, sel.property("value")); if (onChange) onChange(); });
    return sel;
  }
  // A budget menu for the simulated plans (2026-12-17): re-applies the current rule to `list`.
  function budgetSelect(parent, list, onChange) {
    const wrap = d3.select(parent).append("label").attr("class", "kit-rule").text("Budget ");
    const sel = wrap.append("select").attr("id", "budget");
    sel.attr("title", Object.keys(BUDGET_NAMES).map((k) => `${BUDGET_NAMES[k]}: ${BUDGET_DEFS[k]}`).join("\n"));
    sel.selectAll("option").data(Object.keys(BUDGET_NAMES)).join("option").attr("value", (d) => d).text((d) => BUDGET_NAMES[d]);
    if (!(BUDGET in BUDGET_NAMES)) BUDGET = "rule";
    sel.property("value", BUDGET);
    sel.on("change", () => { BUDGET = sel.property("value"); applyRule(list, RULE); if (onChange) onChange(); });
    return sel;
  }
  return { ruleSelect, budgetSelect, width, narrow, tip, untip, pin, close, pinFromHash, setContests, get, link, contestHTML, pinContest, zoom, resetButton };
})();
