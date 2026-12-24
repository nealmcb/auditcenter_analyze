// Restore data shrunk by auditviz.render.pack: {"__f": fields, "__r": rows} -> list of objects
// (null values left out).
function unpack(v) {
  if (Array.isArray(v)) return v.length && typeof v[0] === "number" ? v : v.map(unpack);
  if (v && typeof v === "object") {
    if (v.__f) return v.__r.map((r) => { const o = {}; v.__f.forEach((f, i) => { if (r[i] !== null && r[i] !== undefined) o[f] = unpack(r[i]); }); return o; });
    const o = {}; for (const k in v) o[k] = unpack(v[k]); return o;
  }
  return v;
}
// Shared helpers for the auditviz pages (written 2026-12-09).
const fmt = (x) => (x === null || x === undefined || Number.isNaN(x)) ? "n/a" : Math.round(x).toLocaleString("en-US");
const pct = (x, d = 2) => (x === null || x === undefined) ? "n/a" : (100 * x).toFixed(d) + "%";
// risks as percentages: one decimal, "<0.1%" for tiny nonzero risks
const riskTxt = (x) => { if (x === null || x === undefined || Number.isNaN(x)) return "n/a"; const p = 100 * x; return p === 0 ? "0%" : p < 0.05 ? "<0.1%" : p.toFixed(1) + "%"; };
function hex2rgb(h) { const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
function rampColor(stops, t) {
  // stops: [[pos, "#hex"], ...] with pos ascending in 0..1
  t = Math.max(0, Math.min(1, t));
  for (let i = 1; i < stops.length; i++) {
    if (t <= stops[i][0]) {
      const [p0, c0] = stops[i - 1], [p1, c1] = stops[i];
      const u = p1 === p0 ? 0 : (t - p0) / (p1 - p0);
      const a = hex2rgb(c0), b = hex2rgb(c1);
      return `rgb(${a.map((v, k) => Math.round(v + u * (b[k] - v))).join(",")})`;
    }
  }
  return stops[stops.length - 1][1];
}
function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
function contestTooltip(c, labels) {
  const cs = Object.entries(c.counties || {}).sort((a, b) => b[1] - a[1]);
  const clist = cs.slice(0, 6).map(([k, v]) => `${esc(k)} ${fmt(v)}`).join(", ") + (cs.length > 6 ? `, and ${cs.length - 6} more` : "");
  const plans = (labels.planOrder || []).filter((p) => c.plan_risk && c.plan_risk[p] !== undefined)
    .map((p) => `<tr><td>${esc(labels.plans[p])}</td><td>${riskTxt(c.plan_risk[p])}</td><td>${c.plan_counted[p].toFixed(1)}</td></tr>`).join("");
  const nd = c.needed || {};
  return `<b>${esc(c.name)}</b><br><span class="muted">${esc(c.election)} · ${esc(labels.scopes[c.scope] || c.scope)} · ${esc(labels.classes[c.cls] || c.cls)}</span>
  <table class="tt">
  <tr><td>Ballot cards carrying it</td><td colspan=2>${fmt(c.cards)} (domain ${fmt(c.domain)} ballot cards)</td></tr>
  <tr><td>Counties</td><td colspan=2>${c.n_counties}: ${clist}</td></tr>
  <tr><td>Margin</td><td colspan=2>${fmt(c.margin_votes)} votes = ${pct(c.margin_vote_share)} of ${fmt(c.votes)} votes cast = ${pct(c.margin_share)} of ballot cards</td></tr>
  <tr><td>Ballot cards needed, no discrepancies</td><td colspan=2>${fmt(nd["20"])} at 20% · ${fmt(nd["10"])} at 10% · ${fmt(nd["3"])} at 3% risk</td></tr>
  <tr><td>As audited</td><td colspan=2>measured risk ${riskTxt(c.real_risk)}; <b>Examined:</b> ${fmt(c.real_contest_examined)} of the ${fmt(c.cards)} ballot cards carrying it; <b>Risk sample:</b> ${c.n_counties > 1 ? `${fmt(c.real_domain_examined)} ballot cards counted toward its risk: the cards examined in its counties, each county's share cut back to the lowest county's sampling rate. Cards there that don't carry the contest count too, as neutral, because its margin is spread over all those counties' cards.*<div class="muted">* Each county samples its own cards at its own rate, so the ${fmt(c.real_contest_examined)} examined cards are not a uniform sample of the contest. Counting each county's cards only up to the lowest county's rate gives a sample which is close to, but not strictly, uniform.</div>` : `all ${fmt(c.real_domain_examined)} ballot cards examined in its county, counted toward its risk; cards that don't carry the contest count as neutral`}</td></tr>
  ${plans ? `<tr><th>Simulated plan</th><th>mean risk</th><th>mean ballot cards counted</th></tr>${plans}` : ""}
  <tr><td>Contest group</td><td colspan=2>${c.group < 0 ? "none (not in the simulation's card groups)" : `#${c.group}` + (c.group_size > 1 ? `, shares all its ballot cards with ${c.group_size - 1} other contest(s)` : ", alone on its ballot cards")}</td></tr>
  </table>`;
}
// Targeting rule: "nr" = State districts (statewide contests, and congressional, legislative,
// judicial and CU Regent districts; the only rule with simulated plans), and three smaller tiers
// within it: "sl" State and legislative, "sf" State and federal, "sw" Statewide.
// applyRule swaps each contest's targeted flag and class (and, for "nr", its plan results).
let RULE = "nr";
const RULE_NAMES = { nr: "State districts", sl: "State and legislative", sf: "State and federal", sw: "Statewide" };
const RULE_DEFS = {
  nr: "statewide contests, and congressional, legislative, judicial, State Board of Education and CU Regent districts",
  sl: "statewide contests, and congressional and State Senate and House districts",
  sf: "statewide contests and congressional districts",
  sw: "statewide contests only",
};
// Budget for the simulated plans (2026-12-17; one budget for generals and state primaries since
// 2026-12-21): "rule" = the budget rule, about 90% of what past audits examined; "real" = the
// actual audit's ballot cards.
let BUDGET = "rule";
const BUDGET_NAMES = { rule: "Budget rule", real: "Actual audit's cards" };
const BUDGET_DEFS = {
  rule: "about 90% of what past audits examined: 6,600 ballot cards for each general and state primary, coordinated 7,100, presidential primary 1,600",
  real: "the ballot cards the actual audit of each election drew",
};
function applyRule(list, rule) {
  if (!(rule in RULE_NAMES)) rule = "nr";
  RULE = rule;
  // simulated results under this rule at this budget: key "nr" at the actual audit's cards,
  // "nr|b" at the budget rule
  const key = BUDGET === "rule" ? rule + "|b" : rule;
  for (const c of list) {
    if (!c._s) c._s = { plan_risk: c.plan_risk || {}, plan_counted: c.plan_counted || {}, targeted: !!c.targeted, cls: c.cls };
    const tr = (c.tier_risk || {})[key], tc = (c.tier_counted || {})[key];
    if (rule === "nr") {
      c.plan_risk = tr && Object.keys(tr).length ? tr : (c.plan_risk_nr || {});
      c.plan_counted = tc && Object.keys(tc).length ? tc : (c.plan_counted_nr || {});
      c.targeted = !!c.targeted_no_regional; c.cls = c.cls_nr || c._s.cls;
    } else {
      c.plan_risk = tr || {}; c.plan_counted = tc || {};
      c.targeted = !!c["targeted_" + rule]; c.cls = c["cls_" + rule] || c._s.cls;
    }
    c.limit = (c.limits || {})[key] ?? (c.limits || {})[rule];
  }
}

// Find: every word of the query appears, in any order, in the contest's name or election
// ("boulder mayor" and "mayor boulder" both find "City of Boulder Mayoral Candidates").
function findWords(q) { return q.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim().split(" ").filter((w) => w); }
function matchesFind(c, words) {
  if (!words.length) return true;
  if (!c._hay) c._hay = (c.name + " " + c.election).toLowerCase().replace(/[^a-z0-9]+/g, " ");
  return words.every((w) => c._hay.includes(w));
}
