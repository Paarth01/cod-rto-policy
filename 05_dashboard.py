"""Writes the data block of dashboard.html from results.json, out/ and cod_rto.db, plus the plan's commits from git,
and the parity fixtures.

Usage:  python -I 05_dashboard.py              (after 01_build.py, 02_rto.py and 03_policy.py: needs cod_rto.db and out/)
        python -I 05_dashboard.py --fixtures   (also rewrites checks/fixtures.json for checks/dashboard_parity.js)

The parity test itself needs only dashboard.html and the committed checks/fixtures.json: node checks/dashboard_parity.js

dashboard.html is both the template and the output: only the JSON inside its <script id="data"> tag changes.
The page recomputes everything else in the browser (r_d*, district P_d and labels, break-even c, the policy
curve, the tornado, fee and discount break-evens, test size) and checks itself on load against results.json and,
for the district P_d, out/named_districts.csv.
"""
import base64
import importlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import optimize, stats

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's folder off sys.path
import common as C  # noqa: E402

P3 = importlib.import_module("03_policy")  # the policy formulas: the curve check below and the fixtures
OUT = C.HERE / "out"
R = json.loads(C.RESULTS.read_text(encoding="utf-8"))
S5, S6, S7, PW, S9 = R["section5"], R["section6"], R["section7"], R["section8_power"], R["section9_sensitivity"]
if C.SYNTHETIC:  # explicit checks, not assert: python -O strips asserts
    sys.exit("the dashboard is built from the real results only: unset COD_SYNTHETIC")
for need in (OUT / "districts.csv", OUT / "named_districts.csv", OUT / "boot_main.npz", C.HERE / "cod_rto.db"):
    if not need.exists():
        sys.exit(f"{need.name} is missing: run 01_build.py, 02_rto.py and 03_policy.py first (they need data/raw/)")


def f32(a):
    """Float32 array as base64 (little-endian): 7 significant digits, a third of the JSON size."""
    return base64.b64encode(np.asarray(a, "<f4").tobytes()).decode("ascii")


def mixture_quantile(y, n, kap, mu, q):
    """Quantile of the bootstrap-averaged posterior (the mixture tail_prob averages over)."""
    a, b = y + kap * mu, n - y + kap * (1 - mu)
    return optimize.brentq(lambda x: float(np.mean(stats.beta.cdf(x, a, b))) - q, 1e-9, 1 - 1e-9, xtol=1e-10)


# ---------- districts: the 123 named (n >= 30), as in 03_policy.py ----------
dt = pd.read_csv(OUT / "districts.csv")
named_ref = pd.read_csv(OUT / "named_districts.csv")
named = dt[dt["n"] >= 30].reset_index(drop=True)
if not len(named) == S6["named_districts"] == len(named_ref):
    sys.exit("the named districts in out/districts.csv, out/named_districts.csv and results.json differ in number")
if list(zip(named["state"], named["district"])) != list(zip(named_ref["state"], named_ref["district"])):
    sys.exit("out/districts.csv and out/named_districts.csv list the named districts differently")
bz = np.load(OUT / "boot_main.npz")
kap, mu = bz["kappa"], bz["mu"]
districts = []
for (_, d), (_, ref) in zip(named.iterrows(), named_ref.iterrows()):
    g = int(d["g"])
    districts.append({
        "state": d["state"], "district": d["district"], "y": int(d["y"]), "n": int(d["n"]), "g": g,
        "post": float(d["post_mean"]), "P": float(ref["P"]),
        "q05": mixture_quantile(d["y"], d["n"], kap, mu[:, g], 0.05),
        "q95": mixture_quantile(d["y"], d["n"], kap, mu[:, g], 0.95),
    })


# ---------- policy-curve cells: recomputed exactly as in 03_policy.py, then checked against results.json ----------
def curve_cells():
    orders = C.load_orders()
    known = orders[orders["state"] != "UNKNOWN"]
    key_named = set(zip(named["state"], named["district"]))
    post = dict(zip(zip(dt["state"], dt["district"]), dt["post_mean"]))
    grp = lambda s: s if s in C.STATES18 else "Other"  # noqa: E731
    o = known.assign(r_order=[post.get((s, d), S6["mu_g"][grp(s)]) if isinstance(d, str) else S6["mu_g"][grp(s)]
                              for s, d in zip(known["state"], known["district"])],
                     cell=[f"{s}|{d}" if isinstance(d, str) and (s, d) in key_named else f"{s}|(rest)"
                           for s, d in zip(known["state"], known["district"])])
    cells = o.groupby("cell").agg(r=("r_order", "mean")).reset_index()
    pc = o[o["value"] > 0].groupby("cell").agg(n_pos=("value", "size"), vbar=("value", "mean")).reset_index()
    cells = cells.merge(pc, on="cell", how="left").fillna({"n_pos": 0, "vbar": 0})
    cells = cells.sort_values("r", ascending=False, kind="stable").reset_index(drop=True)
    ref = S7["policy_curve"]["curves"]["base"]
    if list(cells["cell"]) != ref["cell"]:
        sys.exit("policy-curve cells differ from results.json")
    if len(known) != S7["policy_curve"]["normaliser_orders"]:
        sys.exit("the policy curve's order count differs from results.json")
    got = P3.policy_curve(cells, P3.BASE, len(known))
    for k in ("net_change_m", "placed_gmv_lost_rs"):
        if not np.allclose(got[k], ref[k], atol=1e-3):
            sys.exit(f"policy curve {k} differs from results.json")
    return cells, len(known)


cells, norm = curve_cells()


def git(*args):
    return subprocess.run(["git", *args], cwd=C.HERE, capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


if git("rev-parse", "--is-shallow-repository") != "false":
    sys.exit("a shallow clone hides the plan's history: fetch the full history first")
# Full hashes (%H), compared by prefix: %h's length follows core.abbrev and the repository's size.
plan_commits = [dict(zip(("hash", "date", "subject"), line.split("\t", 2)))
                for line in git("log", "--format=%H%x09%ad%x09%s", "--date=short", "--", "ANALYSIS_PLAN.md").splitlines()][::-1]
if len(plan_commits) < 3 or not all(c["hash"].startswith(h) for c, h in zip(plan_commits, ("c328425", "5fad8e6", "319a03b"))):
    sys.exit("the pre-registration commits are not where the page expects them")
for c in plan_commits:
    c["hash"] = c["hash"][:7]

sf = S6["secondary_factors"]
data = {
    "meta": {"resolvedOrders": S6["resolved_orders"], "mayOrders": S5["n_may"], "aprOrders": S6["resolved_orders"] - S5["n_may"],
             "namedShare": S6["named_share_of_resolved"], "allDistricts": S6["districts"], "cancellationRate": R["descriptives"]["cancellation_rate"],
             "merchantOrdersInWindow": R["descriptives"]["merchant_orders_in_window"], "planCommits": plan_commits,
             "versions": {k: v for k, v in R["versions"].items() if k not in ("sha256", "synthetic_seed")},
             "sha256": R["versions"]["sha256"], "inputSha256": {"Amazon Sale Report.csv": C.CSV_SHA, "pincode.csv": C.PIN_SHA}},
    "base": S7["inputs"]["base"], "ranges": S7["inputs"]["ranges"],
    "groups": C.GROUPS, "muG": [S6["mu_g"][g] for g in C.GROUPS], "kappa": S6["kappa"], "rbar": S6["national_rate_apr_may"],
    "boot": {"B": len(kap), "G": mu.shape[1], "kappa": f32(kap), "mu": f32(mu.ravel()), "kappaP5P95": S6["bootstrap"]["kappa_p5_p95"],
             "kappaOnBound": S6["bootstrap"]["kappa_on_bound"]},
    "districts": districts,
    "s5": {k: S5[k] for k in ("lift", "lift_ci95", "G_band", "G_eff", "passed", "band_rate", "may_overall_rate", "april_national_rate",
                              "n_may", "band_share", "inconclusive_few_cells", "undefined_lift_replicates")}
          | {"aprilKappa": S5["april_fit"]["kappa"], "stateOnly": S5["state_only_lift"] | {"band_states": len(S5["state_only_lift"]["band_states"])},
             "auc": S5["auc"], "stateWald": S5["state_heterogeneity_wald"]},
    "band": {"r": S7["tornado"]["band"]["point"]["r"], "rLB": S7["tornado"]["band"]["lower_bound_version"]["r"],
             "label": S7["tornado"]["band"]["point"]["label"]},
    "cells": {"norm": norm, "r": cells["r"].round(10).tolist(), "nPos": cells["n_pos"].astype(int).tolist(),
              "vbar": cells["vbar"].round(4).tolist(), "name": cells["cell"].tolist()},
    "power": {k: PW[k] for k in ("r", "daily_orders", "arms", "alpha", "pincode_cluster_m_p", "population_orders_apr_may", "branch")},
    "weeks": [{"week": w, **v} for w, v in R["descriptives"]["rto_by_iso_week"].items()],
    "factors": {k: {"levels": sf[k]["levels"], "p": sf[k]["p"], "bh": sf[k]["bh_adjusted"], "bhSig": sf[k]["bh_significant_q10"]}
                for k in ("category", "value_quartile", "b2b")} | {"warning": sf["category"]["calibration_warning"],
                                                                    "cutPoints": sf["value_quartile"]["cut_points"]},
    "sensitivity": {k: {"lift": v["lift"]["lift"], "lo": v["lift"]["ci95"][0], "hi": v["lift"]["ci95"][1], "rerun": v["lift"]["rerun"],
                        "candidate": v["candidate"], "watch": v["watch"], "sumP": v["sum_P"]} for k, v in S9.items()},
    # Values the page recomputes at the base inputs and must match on load (the self-check).
    "expect": {"rdStar": S7["thresholds"]["r_d_star"], "rdStarEnds": S7["thresholds"]["r_d_star_range_ends"],
               "constantPrepaid": S7["thresholds"]["constant_prepaid_threshold"], "candidate": S7["labels"]["candidate"],
               "watch": S7["labels"]["watch"], "sumP": S7["labels"]["sum_P"], "bandC": S7["tornado"]["band"]["point"]["break_even_c"],
               "bandCLB": S7["tornado"]["band"]["lower_bound_version"]["break_even_c"],
               "bandNet": S7["tornado"]["band"]["point"]["net_per_1000"], "bandNetLB": S7["tornado"]["band"]["lower_bound_version"]["net_per_1000"],
               "swings": S7["tornado"]["swings"], "aStar": S7["fee_discount_break_evens"]["a_star"],
               "gStar": S7["fee_discount_break_evens"]["g_star"],
               "curve": {k: S7["policy_curve"]["curves"]["base"][v] for k, v in (("cod", "cod_switched"), ("rto", "rto_cost_avoided_m"), ("net", "net_change_m"),
                                                                                  ("gmv", "delivered_gmv_lost_rs"), ("placed", "placed_gmv_lost_rs"))},
               "power": {k: v["n_per_arm"] for k, v in PW["by_delta_c"].items()}, "powerDays": PW["main_days"],
               "nCluster": PW["n_per_arm_pincode_cluster_lower_bound"]},
}

page = C.HERE / "dashboard.html"
html = page.read_text(encoding="utf-8")
block = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")
html, k = re.subn(r'(<script id="data" type="application/json">).*?(</script>)', lambda m: m.group(1) + block + m.group(2), html, flags=re.S)
if k != 1:
    sys.exit(f"expected one data block in dashboard.html, found {k}")
page.write_text(html, encoding="utf-8", newline="\n")
print(f"wrote the data block of dashboard.html ({len(block):,} characters)")

# ---------- fixtures: the Python formulas at random and edge-case inputs ----------
if "--fixtures" in sys.argv:
    rng = np.random.default_rng(20261231)
    boot = {"kappa": kap, "mu": mu}
    nm = named.copy()
    cases = [dict(P3.BASE)] + [dict(P3.BASE, **{k: v}) for k, (lo, hi) in P3.RANGES.items() for v in (lo, hi)]
    cases += [dict(P3.BASE, c=0.95, rho=3.0, lam=0.5), dict(P3.BASE, c=1.0), dict(P3.BASE, c=0.9, delta=0.2),
              dict(P3.BASE, c=0.0), dict(P3.BASE, s=0.99, k=1.0), dict(P3.BASE, lam=0.0, delta=-0.5),
              dict(P3.BASE, k=1.0, lam=0.0, c=0.9, rho=5.0),  # Q = -3.5: prepaid-only never pays
              dict(P3.BASE, c=0.0, lam=0.0)]                   # constant-prepaid threshold is infinite
    for _ in range(120):
        cases.append({"s": float(rng.uniform(0.05, 0.99)), "k": float(rng.uniform(1.0, 20.0)), "c": float(rng.uniform(0, 1)),
                      "lam": float(rng.uniform(0, 4)), "delta": float(rng.uniform(-0.5, 1.0)), "rho": float(rng.uniform(0.5, 5.0))})
    rb = S7["tornado"]["band"]["point"]["r"]
    out = []
    for p in cases:
        T = P3.rd_star(p)
        P = C.tail_prob(nm, boot, T)
        rc, rp = (float(v) for v in P3.rates(rb, p))
        a_star, g_star = {}, {}
        for f in (0.05, 0.10, 0.20):
            den = (1 + f) * (1 - rc) - p["lam"] * rc
            a = f * (1 - rc) / den if den > 0 else np.inf
            a_star[str(f)] = 1.0 if (den <= 0 or a > 1) else a
        for d in (0.05, 0.10, 0.20):
            den = p["s"] * ((1 + p["delta"] - d) * (1 - rp) - p["lam"] * rp - 1 + rc * (1 + p["lam"]))
            gs = (1 - p["s"]) * d * (1 - rp) / den if den > 0 else np.inf
            g_star[str(d)] = None if (den <= 0 or gs > 1) else gs
        cs = P3.c_star(rb, p)
        n_by = []  # every (p, arms, alpha) the page's controls allow; None where Python cannot size it
        for pconv in (1.0, 0.5, 0.05):
            for arms, alpha in ((4, 0.05 / 3), (3, 0.05 / 2), (2, 0.05)):
                try:
                    with np.errstate(divide="raise", invalid="raise", over="raise"):
                        pw = P3.power(PW["r"], p, alpha, arms, PW["daily_orders"], "B", S6["kappa"], PW["pincode_cluster_m_p"], pconv)
                    by = {k: {"n": v["n_per_arm"], "days": v["days"]} for k, v in pw["by_delta_c"].items()}
                    mult = pw["pincode_cluster_multiplier_lower_bound"]
                    for v in by.values():
                        v["nCluster"] = int(np.ceil(v["n"] * mult))
                except (ValueError, ZeroDivisionError, OverflowError, FloatingPointError):
                    by = None
                n_by.append({"p": pconv, "arms": arms, "alpha": alpha, "by": by})
        out.append({"p": p, "rdStar": None if np.isinf(T) else T, "sumP": float(P.sum()),
                    "candidate": int((P >= 0.9).sum()), "watch": int(((P >= 0.5) & (P < 0.9)).sum()),
                    "cStar": None if isinstance(cs, str) else cs, "net": 1000 * p["s"] * float(P3.net_per_cod(rb, p)),
                    "aStar": a_star, "gStar": g_star, "constantPrepaid": (lambda v: None if np.isinf(v) else v)(P3.constant_prepaid_threshold(p, S6["national_rate_apr_may"])),
                    "curveNetLast": P3.policy_curve(cells, p, norm)["net_change_m"][-1],
                    "curveGmvLast": P3.policy_curve(cells, p, norm)["delivered_gmv_lost_rs"][-1], "power": n_by})
    fx = C.HERE / "checks" / "fixtures.json"
    fx.parent.mkdir(exist_ok=True)
    fx.write_text(json.dumps({"bandR": rb, "cases": out}, separators=(",", ":"), allow_nan=False), encoding="utf-8", newline="\n")
    print(f"wrote {len(out)} fixture cases to {fx.relative_to(C.HERE)}")
