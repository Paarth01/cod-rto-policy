"""Shared code for 02_rto.py and 03_policy.py (ANALYSIS_PLAN.md sections 5-7).

Synthetic mode: set COD_SYNTHETIC=<seed> to replace every real RTO label with a fake one (district rates
drawn from a Beta with mean 0.07 and concentration 100). Used to dry-run and review the code before the
single real run; outputs then go to results_synthetic.json and never touch results.json.
"""
import hashlib
import json
import os
import platform
import sqlite3
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import statsmodels
from scipy import optimize, special, stats

HERE = Path(__file__).resolve().parent
RAW = HERE / "data" / "raw"
DB = HERE / "cod_rto.db"
SEED = 20261230
CSV_SHA = "ac9a366da5f3af418831fa53da9eebfc3b3838803e3774eec97dbcb291441beb"
PIN_SHA = "84af12fa29adddedfa9addcf46546000d89d2e2899b2993dc88050fafc8861e2"
STATES18 = ["MAHARASHTRA", "KARNATAKA", "UTTAR PRADESH", "TAMIL NADU", "TELANGANA", "KERALA", "DELHI",
            "WEST BENGAL", "ANDHRA PRADESH", "GUJARAT", "HARYANA", "RAJASTHAN", "MADHYA PRADESH", "PUNJAB",
            "BIHAR", "ODISHA", "ASSAM", "UTTARAKHAND"]
GROUPS = STATES18 + ["Other"]  # the fixed section-6 order
SYNTHETIC = os.environ.get("COD_SYNTHETIC")
RESULTS = HERE / ("results_synthetic.json" if SYNTHETIC else "results.json")


def check_hashes():
    """Section 2: every analysis script stops if either input's hash differs."""
    csv = zipfile.ZipFile(RAW / "archive.zip").read("Amazon Sale Report.csv")
    assert hashlib.sha256(csv).hexdigest() == CSV_SHA, "Amazon Sale Report.csv hash differs from the plan"
    assert hashlib.sha256((RAW / "pincode.csv").read_bytes()).hexdigest() == PIN_SHA, "pincode.csv hash differs"


def versions():
    code = {f: hashlib.sha256((HERE / f).read_bytes()).hexdigest()
            for f in ["01_build.py", "sql/01_clean.sql", "common.py", "02_rto.py", "03_policy.py", "ANALYSIS_PLAN.md"]}
    return {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
            "pandas": pd.__version__, "statsmodels": statsmodels.__version__, "synthetic_seed": SYNTHETIC,
            "sha256": code}


def load_orders(june=False, narrow=False, drop_ambiguous=False):
    """Resolved merchant orders (section 3). june: include June (check 1). narrow: drop Returning to Seller
    (check 2). drop_ambiguous: orders on 2+-district pincodes lose their district (check 4)."""
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    df = pd.read_sql("SELECT order_id, date, period, state, district, pin, value, category, b2b, rto, "
                     "returning_to_seller, in_window FROM orders WHERE resolved = 1", con)
    ambiguous = {r[0] for r in con.execute("SELECT pin FROM pin_pairs GROUP BY pin HAVING COUNT(*) > 1")}
    con.close()
    if SYNTHETIC:  # drawn on the June-inclusive set so a window change never redraws a label
        df["rto"] = synthetic_rto(df, int(SYNTHETIC))
    if not june:
        df = df[df["in_window"] == 1]
    if narrow and not SYNTHETIC:  # in synthetic mode the flag would leak real outcomes, so nothing is dropped
        df = df[df["returning_to_seller"] == 0]
    df["district"] = df["district"].where(df["district"].notna(), None)
    if drop_ambiguous:
        df.loc[df["pin"].isin(ambiguous), "district"] = None
    df["group"] = np.where(df["state"].isin(STATES18), df["state"], np.where(df["state"] == "UNKNOWN", None, "Other"))
    return df.reset_index(drop=True)


def synthetic_rto(df, seed):
    rng = np.random.default_rng(seed)
    key = df["state"].astype(str) + "|" + df["district"].fillna("").astype(str)
    keys = sorted(key.unique())
    rate = dict(zip(keys, rng.beta(0.07 * 100, 0.93 * 100, len(keys))))
    return (rng.random(len(df)) < key.map(rate).to_numpy()).astype(int)


def district_table(orders):
    """One row per (state, district) with y RTOs among n resolved orders, sorted by (state, district)."""
    d = orders[orders["district"].notna()]
    t = d.groupby(["state", "district"]).agg(y=("rto", "sum"), n=("rto", "size")).reset_index()
    t["group"] = np.where(t["state"].isin(STATES18), t["state"], "Other")
    t["g"] = t["group"].map({g: i for i, g in enumerate(GROUPS)}).astype(int)
    return t.sort_values(["state", "district"]).reset_index(drop=True)


# ---------- section 6: beta-binomial maximum likelihood ----------
LO_MU, HI_MU = special.logit(1e-4), special.logit(1 - 1e-4)
LO_K, HI_K = np.log(10), np.log(1000)


def _nll(x, y, n, g, G):
    """Negative of sum(betabinom.logpmf) and its analytic gradient in (logit mu_g, log kappa)."""
    mu = special.expit(x[:G])[g]
    k = np.exp(x[G])
    a, b = k * mu, k * (1 - mu)
    ll = stats.betabinom.logpmf(y, n, a, b).sum()
    psi_ab, psi_nab = special.digamma(a + b), special.digamma(n + a + b)
    da = special.digamma(y + a) - psi_nab - special.digamma(a) + psi_ab
    db = special.digamma(n - y + b) - psi_nab - special.digamma(b) + psi_ab
    g_theta = np.bincount(g, (da - db) * k * mu * (1 - mu), G)
    g_phi = np.sum(da * a + db * b)
    return -ll, -np.r_[g_theta, g_phi]


def _fit_once(y, n, g, G, kappa0):
    ys, ns = np.bincount(g, y, G), np.bincount(g, n, G)
    x0 = np.r_[special.logit((ys + 0.5) / (ns + 1)), np.log(kappa0)]
    bounds = [(LO_MU, HI_MU)] * G + [(LO_K, HI_K)]
    res = optimize.minimize(_nll, x0, args=(y, n, g, G), jac=True, method="L-BFGS-B", bounds=bounds)
    on_bound = bool(np.any(np.isclose(res.x[:G], LO_MU, atol=1e-6) | np.isclose(res.x[:G], HI_MU, atol=1e-6))
                    or np.isclose(res.x[G], LO_K, atol=1e-6) or np.isclose(res.x[G], HI_K, atol=1e-6))
    return {"mu": special.expit(res.x[:G]), "kappa": float(np.exp(res.x[G])), "loglik": float(-res.fun),
            "success": bool(res.success), "on_bound": on_bound, "kappa_on_bound": bool(
                np.isclose(res.x[G], LO_K, atol=1e-6) or np.isclose(res.x[G], HI_K, atol=1e-6))}


def fit_bb(y, n, g, G):
    """Main fit with the plan's fallback: if success is False, refit from kappa 10 and 1000, keep the best."""
    fits = [_fit_once(y, n, g, G, 100.0)]
    if not fits[0]["success"]:
        fits += [_fit_once(y, n, g, G, 10.0), _fit_once(y, n, g, G, 1000.0)]
    best = max(fits, key=lambda f: f["loglik"])
    best = dict(best, all_fits=[{k: v for k, v in f.items() if k != "mu"} for f in fits])
    return best


def bootstrap_bb(y, n, g, G, B=1000):
    """B within-group resamples of units with replacement (groups in fixed order, units in table order)."""
    rng = np.random.default_rng(SEED)
    idx_by_g = [np.flatnonzero(g == j) for j in range(G)]
    kap, mus, bad, onb, konb = np.empty(B), np.empty((B, G)), 0, 0, 0
    for b in range(B):
        take = np.concatenate([ix[rng.integers(0, len(ix), len(ix))] for ix in idx_by_g if len(ix)])
        f = _fit_once(y[take], n[take], g[take], G, 100.0)
        kap[b], mus[b] = f["kappa"], f["mu"]
        bad += not f["success"]
        onb += f["on_bound"]
        konb += f["kappa_on_bound"]
    return {"kappa": kap, "mu": mus, "non_converged": int(bad), "on_bound": int(onb), "kappa_on_bound": int(konb)}


# ---------- section 5: band, lift, bootstrap ----------
def make_cells(orders_may, score_of_district, mu_by_group, national):
    """May cells: districts, one no-district cell per state, one UNKNOWN cell, with scores (section 5 step 2-3)."""
    o = orders_may.copy()
    o["cdistrict"] = o["district"].fillna("")
    c = o.groupby(["state", "cdistrict"]).agg(y=("rto", "sum"), n=("rto", "size")).reset_index()
    c["group"] = np.where(c["state"].isin(STATES18), c["state"], np.where(c["state"] == "UNKNOWN", None, "Other"))

    def score(r):
        if r["state"] == "UNKNOWN":
            return national
        if r["cdistrict"] and (r["state"], r["cdistrict"]) in score_of_district:
            return score_of_district[(r["state"], r["cdistrict"])]
        return mu_by_group[r["group"]]
    c["score"] = c.apply(score, axis=1)
    c = c[c["n"] > 0]
    return c.sort_values(["state", "cdistrict"]).reset_index(drop=True)


def band_weights(scores, n, share=0.20):
    """Blocks of equal score, highest first; the crossing block is fractionally weighted to give exactly 20%."""
    scores, n = np.asarray(scores, float), np.asarray(n, float)
    target = share * n.sum()
    w = np.zeros(len(scores))
    above = 0.0
    for s in sorted(set(scores), reverse=True):
        blk = scores == s
        nb = n[blk].sum()
        if above + nb <= target:
            w[blk] = 1.0
            above += nb
            if above == target:
                break
        else:
            w[blk] = (target - above) / nb
            break
    return w


def lift_point(w, y, n):
    return (np.sum(w * y) / np.sum(w * n)) / (np.sum(y) / np.sum(n))


def lift_bootstrap(w, y, n, stratum, B=10_000):
    """Stratified cluster bootstrap: per resample, draw band-stratum cells first, then the rest."""
    rng = np.random.default_rng(SEED)
    band, rest = np.flatnonzero(stratum), np.flatnonzero(~stratum)
    out = np.empty(B)
    for b in range(B):
        ib = band[rng.integers(0, len(band), len(band))]
        ir = rest[rng.integers(0, len(rest), len(rest))]
        num = np.sum(w[ib] * y[ib]) / np.sum(w[ib] * n[ib])
        den = (y[ib].sum() + y[ir].sum()) / (n[ib].sum() + n[ir].sum())
        with np.errstate(invalid="ignore", divide="ignore"):
            out[b] = num / den  # 0/0 gives NaN: the interval becomes NaN and the test fails closed
    return out


def auc_cells(score, y, n, mult=None):
    """AUC of a cell-level score for order outcomes; ties count 1/2. mult = cell multiplicities."""
    m = np.ones(len(score)) if mult is None else mult
    lv, inv = np.unique(score, return_inverse=True)
    P = np.bincount(inv, m * y, len(lv))
    N = np.bincount(inv, m * (n - y), len(lv))
    below = np.concatenate([[0.0], np.cumsum(N)[:-1]])
    return float(np.sum(P * (below + 0.5 * N)) / (P.sum() * N.sum()))


def auc_bootstrap(score, y, n, B=10_000):
    rng = np.random.default_rng(SEED)
    G = len(score)
    out = np.empty(B)
    for b in range(B):
        mult = np.bincount(rng.integers(0, G, G), minlength=G).astype(float)
        out[b] = auc_cells(score, y, n, mult)
    return out


def write_results(section, payload):
    data = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    data[section] = payload
    data["versions"] = versions()
    RESULTS.write_text(json.dumps(data, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)),
                       encoding="utf-8")


# ---------- runners shared by 02 (main analysis) and 03 (sensitivity checks) ----------
def run_section5(orders, with_descriptives=True):
    """Section 5: fit on April only, score May, band, lift with stratified bootstrap, pass rule."""
    apr, may = orders[orders["period"] == "apr"], orders[orders["period"] == "may"]
    dt = district_table(apr)
    fit = fit_bb(dt["y"].to_numpy(float), dt["n"].to_numpy(float), dt["g"].to_numpy(), len(GROUPS))
    mu_by_group = dict(zip(GROUPS, fit["mu"]))
    k = fit["kappa"]
    post = (dt["y"] + k * dt["group"].map(mu_by_group)) / (dt["n"] + k)
    score_of = dict(zip(zip(dt["state"], dt["district"]), post))
    national = float(apr["rto"].mean())
    cells = make_cells(may, score_of, mu_by_group, national)
    y, n = cells["y"].to_numpy(float), cells["n"].to_numpy(float)
    w = band_weights(cells["score"], n)
    boot = lift_bootstrap(w, y, n, w > 0)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    g_band = int((w > 0).sum())
    out = {
        "april_fit": {"kappa": fit["kappa"], "kappa_on_bound": fit["kappa_on_bound"], "on_bound": fit["on_bound"],
                      "success": fit["success"], "all_fits": fit["all_fits"],
                      "mu_g": dict(zip(GROUPS, map(float, fit["mu"])))},
        "april_national_rate": national, "may_overall_rate": float(y.sum() / n.sum()),
        "n_may": int(n.sum()), "band_share": float(np.sum(w * n) / n.sum()),
        "band_rate": float(np.sum(w * y) / np.sum(w * n)),
        "lift": float(lift_point(w, y, n)), "lift_ci95": [float(lo), float(hi)],
        "G_band": g_band, "G_eff": float(np.sum(w * n) ** 2 / np.sum((w * n) ** 2)),
        "passed": bool(lo > 1 and g_band >= 10), "inconclusive_few_cells": g_band < 10,
        "undefined_lift_replicates": int(np.isnan(boot).sum()),
    }
    cells["w"] = w
    if with_descriptives:
        # state-only lift: states (and UNKNOWN) ranked by April mu_g; resampling units stay cells
        s_score = np.where(cells["state"] == "UNKNOWN", national, cells["group"].map(mu_by_group))
        st = pd.DataFrame({"state": cells["state"], "score": s_score, "n": n}).groupby("state").agg(
            score=("score", "first"), n=("n", "sum")).sort_index()
        ws = dict(zip(st.index, band_weights(st["score"], st["n"])))
        cw = cells["state"].map(ws).to_numpy(float)
        sboot = lift_bootstrap(cw, y, n, cw > 0)
        out["state_only_lift"] = {"lift": float(lift_point(cw, y, n)),
                                  "ci95": [float(v) for v in np.percentile(sboot, [2.5, 97.5])],
                                  "band_states": sorted(s for s, v in ws.items() if v > 0)}
        aboot = auc_bootstrap(cells["score"].to_numpy(float), y, n)
        out["auc"] = {"auc": auc_cells(cells["score"].to_numpy(float), y, n),
                      "ci95": [float(v) for v in np.percentile(aboot, [2.5, 97.5])]}
    return out, cells


def fit_window(orders, B=1000):
    """Section 6 on a window: point fit, bootstrap fits, district table with posterior means."""
    dt = district_table(orders)
    y, n, g = dt["y"].to_numpy(float), dt["n"].to_numpy(float), dt["g"].to_numpy()
    fit = fit_bb(y, n, g, len(GROUPS))
    boot = bootstrap_bb(y, n, g, len(GROUPS), B)
    mu_d = fit["mu"][g]
    dt["post_mean"] = (y + fit["kappa"] * mu_d) / (n + fit["kappa"])
    dt["mu_g"] = mu_d
    return dt, fit, boot


def tail_prob(dt, boot, T):
    """P_d = average over bootstrap fits of P(r_d > T); T may be a scalar or one value per district."""
    T = np.broadcast_to(np.asarray(T, float), (len(dt),))
    y, n, g = dt["y"].to_numpy(float), dt["n"].to_numpy(float), dt["g"].to_numpy()
    P = np.empty(len(dt))
    for i in range(len(dt)):
        P[i] = 0.0 if np.isinf(T[i]) else float(np.mean(
            stats.beta.sf(T[i], y[i] + boot["kappa"] * boot["mu"][:, g[i]],
                          n[i] - y[i] + boot["kappa"] * (1 - boot["mu"][:, g[i]]))))
    return P
