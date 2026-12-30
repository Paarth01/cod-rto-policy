"""Sections 5-6 of ANALYSIS_PLAN.md: the April -> May test, shrinkage, secondary factors, descriptive model.

Usage:  python -I 02_rto.py                      (real outcomes -> results.json, out/)
        COD_SYNTHETIC=1 python -I 02_rto.py      (fake outcomes -> results_synthetic.json, out_synthetic/)
"""
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.genmod import families
from statsmodels.genmod.generalized_linear_model import GLM

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's folder off sys.path
import common as C  # noqa: E402

OUT = C.HERE / ("out_synthetic" if C.SYNTHETIC else "out")
# Found in the synthetic dry run, before the real run (see the plan's change log). Descriptive outputs only.
CAL_STATE = ("not evidence of geographic differences: on 40 synthetic datasets with district noise but no state "
             "effect, this cluster-robust state test rejected 75% of the time at nominal 5% (states dominated by "
             "one district leave too few effective clusters). Use the section-5 out-of-time lift instead.")
CAL_FACTORS = ("anti-conservative on this cluster structure (648 clusters, effective about 56): on 2,500 synthetic "
               "null datasets each test rejected 7-8% at nominal 5%, and BH flagged at least one factor in about "
               "15% at q = 0.10. A BH-significant factor is weaker evidence than its p-value suggests.")


def cluster_ids(o):
    return o["state"] + "|" + o["district"].fillna("")


def dummies(s, levels):
    """(levels - 1) dummies, dropping the first level of the given order."""
    return np.column_stack([(s == lv).to_numpy(float) for lv in levels[1:]])


def score_test(y, X, cl):
    """Cluster-robust score test against the intercept-only model (section 6)."""
    xc, yc = X - X.mean(0), y - y.mean()
    u = pd.DataFrame(xc * yc[:, None]).groupby(cl.to_numpy()).sum().to_numpy()
    U, V = u.sum(0), u.T @ u
    T = float(U @ np.linalg.solve(V, U))
    return T, float(stats.chi2.sf(T, X.shape[1]))


def factor_test(o, col, levels):
    y = o["rto"].to_numpy(float)
    X = dummies(o[col], levels)
    cl = cluster_ids(o)
    counts = o.groupby(col)["rto"].agg(n="size", rto="sum").reindex(levels).fillna(0)
    sep = bool(((counts["rto"] == 0) | (counts["rto"] == counts["n"])).any())
    out = {"levels": {str(k): {"n": int(v["n"]), "rto": int(v["rto"]),
                               "rate": float(v["rto"] / v["n"]) if v["n"] else None} for k, v in counts.iterrows()}}
    if sep:
        T, p = score_test(y, X, cl)
        out.update(test="cluster-robust score test (a level has 0 RTO or 0 delivered)", stat=T, df=X.shape[1], p=p)
    else:
        Xc = np.column_stack([np.ones(len(y)), X])
        res = GLM(y, Xc, family=families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(cl)[0]})
        R = np.eye(Xc.shape[1])[1:]
        wt = res.wald_test(R, use_f=False, scalar=True)
        out.update(test="cluster-robust Wald (chi2)", stat=float(wt.statistic), df=X.shape[1], p=float(wt.pvalue),
                   coef=dict(zip([str(v) for v in levels[1:]], map(float, res.params[1:]))))
    return out


def bh(pvals, q=0.10):
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    m = len(p)
    adj = np.minimum.accumulate((p[order] * m / np.arange(1, m + 1))[::-1])[::-1]
    out = np.empty(m)
    out[order] = np.minimum(adj, 1)
    return out, out <= q


def main():
    C.check_hashes()
    OUT.mkdir(exist_ok=True)
    orders = C.load_orders()

    # ---------- section 5 ----------
    s5, cells = C.run_section5(orders)
    cells.to_csv(OUT / "may_cells.csv", index=False)

    # ---------- section 6: April-May fit, bootstrap ----------
    dt, fit, boot = C.fit_window(orders, B=1000)
    named = dt[dt["n"] >= 30]
    np.savez(OUT / "boot_main.npz", kappa=boot["kappa"], mu=boot["mu"])
    dt.to_csv(OUT / "districts.csv", index=False)
    s6 = {"kappa": fit["kappa"], "kappa_on_bound": fit["kappa_on_bound"], "on_bound": fit["on_bound"],
          "success": fit["success"], "all_fits": fit["all_fits"], "mu_g": dict(zip(C.GROUPS, map(float, fit["mu"]))),
          "bootstrap": {"B": len(boot["kappa"]), "kappa_p5_p95": [float(v) for v in np.percentile(boot["kappa"], [5, 95])],
                        "non_converged": boot["non_converged"], "on_bound": boot["on_bound"],
                        "kappa_on_bound": boot["kappa_on_bound"]},
          "districts": int(len(dt)), "named_districts": int(len(named)),
          "named_share_of_resolved": float(named["n"].sum() / len(orders)),
          "national_rate_apr_may": float(orders["rto"].mean()), "resolved_orders": int(len(orders))}

    # ---------- section 6: secondary factors and descriptive model ----------
    smp = orders[(orders["value"] > 0) & (orders["state"] != "UNKNOWN")].copy()
    q = np.percentile(smp["value"], [25, 50, 75])
    smp["value_q"] = pd.cut(smp["value"], [-np.inf, *q, np.inf], right=True, labels=["Q1", "Q2", "Q3", "Q4"]).astype(str)
    cats = sorted(smp["category"].unique())
    factors = {"value_quartile": factor_test(smp, "value_q", ["Q1", "Q2", "Q3", "Q4"]),
               "category": factor_test(smp, "category", cats),
               "b2b": factor_test(smp, "b2b", [0, 1])}
    adj, rej = bh([f["p"] for f in factors.values()])
    for (k, f), a, r in zip(factors.items(), adj, rej):
        f.update(bh_adjusted=float(a), bh_significant_q10=bool(r), calibration_warning=CAL_FACTORS)
    factors["value_quartile"]["cut_points"] = [float(v) for v in q]
    zero = orders[orders["value"] == 0]
    factors["zero_value_orders"] = {"n": int(len(zero)), "rto": int(zero["rto"].sum()),
                                    "rate": float(zero["rto"].mean()), "note": "descriptive, outside the tests"}

    grp = smp["group"].astype(str)
    y = smp["rto"].to_numpy(float)
    cl = pd.factorize(cluster_ids(smp))[0]
    Xg = dummies(grp, C.GROUPS)
    res_h = GLM(y, np.column_stack([np.ones(len(y)), Xg]), family=families.Binomial()).fit(
        cov_type="cluster", cov_kwds={"groups": cl})
    wt_h = res_h.wald_test(np.eye(1 + Xg.shape[1])[1:], use_f=False, scalar=True)
    X = np.column_stack([np.ones(len(y)), Xg, dummies(smp["value_q"], ["Q1", "Q2", "Q3", "Q4"]),
                         dummies(smp["category"], cats), dummies(smp["b2b"], [0, 1])])
    res_m = GLM(y, X, family=families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": cl})
    R = np.zeros((Xg.shape[1], X.shape[1]))
    R[:, 1:1 + Xg.shape[1]] = np.eye(Xg.shape[1])
    wt_m = res_m.wald_test(R, use_f=False, scalar=True)
    s5["state_heterogeneity_wald"] = {"stat": float(wt_h.statistic), "df": Xg.shape[1], "p": float(wt_h.pvalue),
                                      "calibration_warning": CAL_STATE}
    descriptive_model = {"state_wald_stat": float(wt_m.statistic), "df": Xg.shape[1], "p": float(wt_m.pvalue),
                         "geography_survives_adjustment": bool(wt_m.pvalue < 0.05), "n_orders": int(len(y)),
                         "clusters": int(cl.max() + 1), "calibration_warning": CAL_STATE}

    # ---------- descriptives ----------
    con = sqlite3.connect(f"file:{C.DB}?mode=ro", uri=True)
    canc = pd.read_sql("SELECT outcome FROM orders WHERE in_window = 1", con)["outcome"]
    con.close()
    week = pd.to_datetime(orders["date"]).dt.isocalendar()
    by_week = orders.assign(wk=week["year"].astype(str) + "-W" + week["week"].astype(str).str.zfill(2)).groupby(
        "wk")["rto"].agg(["size", "mean"])
    descriptives = {"cancellation_rate": float((canc == "cancelled").mean()), "merchant_orders_in_window": int(len(canc)),
                    "rto_by_iso_week": {k: {"n": int(v["size"]), "rate": float(v["mean"])} for k, v in by_week.iterrows()},
                    "april_rate": float(orders.loc[orders["period"] == "apr", "rto"].mean()),
                    "may_rate": float(orders.loc[orders["period"] == "may", "rto"].mean())}

    C.write_results("section5", s5)
    C.write_results("section6", s6 | {"secondary_factors": factors, "descriptive_model": descriptive_model})
    C.write_results("descriptives", descriptives)
    print(("SYNTHETIC OUTCOMES (seed %s) - not real results\n" % C.SYNTHETIC) if C.SYNTHETIC else "", end="")
    print(f"Section 5: lift {s5['lift']:.3f} (95% {s5['lift_ci95'][0]:.3f}-{s5['lift_ci95'][1]:.3f}), "
          f"G_band {s5['G_band']}, G_eff {s5['G_eff']:.1f}, passed {s5['passed']}")
    print(f"           state-only lift {s5['state_only_lift']['lift']:.3f}, AUC {s5['auc']['auc']:.3f} "
          f"({s5['auc']['ci95'][0]:.3f}-{s5['auc']['ci95'][1]:.3f})")
    print(f"Section 6: kappa {fit['kappa']:.1f} (bootstrap 5-95%: {s6['bootstrap']['kappa_p5_p95'][0]:.0f}-"
          f"{s6['bootstrap']['kappa_p5_p95'][1]:.0f}; non-converged {boot['non_converged']}, on bound {boot['on_bound']} "
          f"(kappa {boot['kappa_on_bound']})); "
          f"named districts {len(named)}")
    for k in ["value_quartile", "category", "b2b"]:
        f = factors[k]
        print(f"           {k}: p {f['p']:.3f}, BH {f['bh_adjusted']:.3f}, significant {f['bh_significant_q10']} ({f['test']})")
    print(f"           geography survives adjustment: {descriptive_model['geography_survives_adjustment']} "
          f"(p {descriptive_model['p']:.3f}); state heterogeneity p {s5['state_heterogeneity_wald']['p']:.3f}")
    print(f"Wrote {C.RESULTS.name}")


if __name__ == "__main__":
    main()
