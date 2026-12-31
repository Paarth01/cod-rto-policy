// Parity test: the page's own formulas (cut from dashboard.html) against the Python formulas (checks/fixtures.json).
// Usage:  node checks/dashboard_parity.js          (Node 16 or later; needs only dashboard.html and checks/fixtures.json)
// To regenerate the fixtures (needs the data and the outputs of 01-03): python -I 05_dashboard.py --fixtures
// Every comparison is counted; the run fails if any is skipped, non-finite where Python is finite, or different.
"use strict";
const fs = require("fs"), path = require("path"), vm = require("vm");
const root = path.join(__dirname, "..");
const html = fs.readFileSync(path.join(root, "dashboard.html"), "utf8");
const logicSrc = html.match(/<script id="logic">([\s\S]*?)<\/script>/)[1];
const DATA = JSON.parse(html.match(/<script id="data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const sandbox = { module: { exports: {} }, atob, Math, Float32Array, Float64Array, Uint8Array, Infinity, isFinite };
vm.runInNewContext(logicSrc, sandbox);
const L = sandbox.module.exports;
const FX = JSON.parse(fs.readFileSync(path.join(__dirname, "fixtures.json"), "utf8"));

const prep = L.prepare(DATA.districts, DATA.boot);
const fails = [], notes = [];
let checked = 0, expected = 0;
/** Python writes an infinite value as null; the page must then return Infinity. */
const eqInf = (page, py, tol) => py == null ? page === Infinity : isFinite(page) && Math.abs(page - py) <= tol * Math.max(1, Math.abs(py));
/** null means the same thing on both sides here ("never pays"). */
const eqNull = (page, py, tol) => py == null ? page == null : page != null && isFinite(page) && Math.abs(page - py) <= tol * Math.max(1, Math.abs(py));
const eq = (page, py, tol, rel = true) => isFinite(page) && Math.abs(page - py) <= tol * (rel ? Math.max(1, Math.abs(py)) : 1);
function check(i, what, ok, got, want) { checked++; if (!ok) fails.push(`case ${i} ${what}: page ${JSON.stringify(got)} vs python ${JSON.stringify(want)}`); }

const pw = DATA.power, rb = FX.bandR;
if (Math.abs(rb - DATA.band.r) > 1e-15) throw new Error("fixture band rate differs from the page's");
FX.cases.forEach((c, i) => {
  const p = c.p, T = L.rdStar(p);
  expected += 14;
  check(i, "r_d*", eqInf(T, c.rdStar, 1e-10), T, c.rdStar);
  const P = L.tailProbs(T, prep);
  let s = 0, cand = 0, watch = 0, edge = 0;
  for (const x of P) { s += x; const lab = L.label(x); if (lab === "candidate") cand++; else if (lab === "watch") watch++; if (Math.abs(x - 0.9) < 1e-7 || Math.abs(x - 0.5) < 1e-7) edge++; }
  check(i, "sum P_d", eq(s, c.sumP, 2e-6, false), s, c.sumP);
  if (edge) notes.push(`case ${i}: ${edge} P_d within 1e-7 of a label cut; counts may differ by float rounding`);
  check(i, "candidate/watch", (cand === c.candidate && watch === c.watch) || edge > 0, [cand, watch], [c.candidate, c.watch]);
  check(i, "break-even c", eqNull(L.cStar(rb, p), c.cStar, 1e-10), L.cStar(rb, p), c.cStar);
  check(i, "net per 1,000", eq(1000 * p.s * L.netPerCod(rb, p), c.net, 1e-10), 1000 * p.s * L.netPerCod(rb, p), c.net);
  for (const f of ["0.05", "0.1", "0.2"]) check(i, "a* " + f, eq(L.aStar(+f, rb, p), c.aStar[f], 1e-10), L.aStar(+f, rb, p), c.aStar[f]);
  for (const d of ["0.05", "0.1", "0.2"]) check(i, "g* " + d, eqNull(L.gStar(+d, rb, p), c.gStar[d], 1e-10), L.gStar(+d, rb, p), c.gStar[d]);
  const cp = L.constantPrepaid(p, DATA.rbar);
  check(i, "constant-prepaid threshold", eqInf(cp, c.constantPrepaid, 1e-10), cp, c.constantPrepaid);
  const cv = L.policyCurve(DATA.cells, p, DATA.cells.norm);
  check(i, "policy curve net, end", eq(+cv.net[cv.net.length - 1].toFixed(4), c.curveNetLast, 2e-4, false), cv.net[cv.net.length - 1], c.curveNetLast);
  check(i, "policy curve GMV, end", eq(cv.gmv[cv.gmv.length - 1], c.curveGmvLast, 1e-6), cv.gmv[cv.gmv.length - 1], c.curveGmvLast);
  for (const v of c.power) {
    const r = L.power(pw.r, p, v.alpha, v.arms, pw.daily_orders, DATA.kappa, pw.pincode_cluster_m_p, v.p, [0.05, 0.1, 0.2]);
    const tag = `power p=${v.p} arms=${v.arms}`;
    if (v.by == null) { expected += 1; check(i, tag + " degenerate", [0.05, 0.1, 0.2].every(k => !r.by[k].ok), [0.05, 0.1, 0.2].map(k => r.by[k].ok), "not sizable"); continue; }
    for (const k of ["0.05", "0.1", "0.2"]) {
      const want = v.by[k], got = r.by[+k];
      expected += 3;
      check(i, `${tag} n ${k}`, got.ok && got.n === want.n, got.n, want.n);
      check(i, `${tag} days ${k}`, eq(got.days, want.days, 1e-9), got.days, want.days);
      check(i, `${tag} cluster n ${k}`, got.nCluster === want.nCluster, got.nCluster, want.nCluster);
    }
  }
});
const z = [[0.975, 1.959963984540054], [0.8, 0.8416212335729143], [1 - 0.05 / 6, 2.3939797998185104], [0.999999, 4.753424308817087], [1e-7, -5.1993375821928165]];
expected += z.length;
z.forEach(([q, v], i) => check("z" + i, "normPpf(" + q + ")", Math.abs(L.normPpf(q) - v) < 1e-12, L.normPpf(q), v));
console.log(`${checked} comparisons (expected ${expected}) over ${FX.cases.length} input sets: ${fails.length} failed`);
notes.forEach(n => console.log("note: " + n));
if (checked !== expected) fails.push(`made ${checked} comparisons, expected ${expected}`);
if (fails.length) { console.log(fails.slice(0, 40).join("\n")); process.exit(1); }
