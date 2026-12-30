"""Sections 7-9 of ANALYSIS_PLAN.md: break-even, labels, policy curve, tornado, fee/discount break-evens,
test power, and the six sensitivity checks. Run after 02_rto.py.

Usage:  python -I 03_policy.py                      (real outcomes)
        COD_SYNTHETIC=1 python -I 03_policy.py      (fake outcomes, after COD_SYNTHETIC=1 02_rto.py)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's folder off sys.path
import common as C  # noqa: E402

OUT = C.HERE / ("out_synthetic" if C.SYNTHETIC else "out")
BASE = {"s": 0.72, "k": 8.2, "c": 0.5, "lam": 1.0, "delta": 0.0, "rho": 1.0}
RANGES = {"s": (0.40, 0.90), "k": (7.1, 13.0), "c": (0.2, 0.8), "lam": (0.5, 2.0), "delta": (-0.1, 0.3), "rho": (1.0, 3.0)}
DAYS = 62  # 31 Mar - 31 May


def ends():
    for name, (lo, hi) in RANGES.items():
        for end, v in (("low", lo), ("high", hi)):
            yield f"{name}_{end}", dict(BASE, **{name: v})


def D(p):
    return p["s"] * p["k"] + 1 - p["s"]


def rd_star(p):
    """Main-parametrisation threshold on the district rate (section 7), with the Q <= 0 and c(1+delta) >= 1 rules."""
    Q = (1 + p["lam"]) * p["k"] - p["c"] * p["rho"] * (1 + p["delta"] + p["lam"])
    if Q <= 0:
        return np.inf
    if p["c"] * (1 + p["delta"]) >= 1:
        return 0.0
    return D(p) * (1 - p["c"] * (1 + p["delta"])) / Q


def rates(r, p):
    rp = np.asarray(r, float) / D(p)
    return np.minimum(p["k"] * rp, 1.0), rp  # r_c capped at 1


def net_per_cod(r, p):
    rc, rp = rates(r, p)
    return (1 + p["lam"]) * (rc - p["c"] * p["rho"] * rp) - (1 - p["c"]) + p["c"] * p["delta"] * (1 - p["rho"] * rp)


def c_star(r, p):
    rc, rp = (float(v) for v in rates(r, p))
    num = 1 - rc * (1 + p["lam"])
    den = (1 + p["delta"]) * (1 - p["rho"] * rp) - p["lam"] * p["rho"] * rp
    if num <= 0:
        return 0.0
    if den <= 0 or num / den >= 1:
        return "prepaid-only never pays"
    return num / den


def constant_prepaid_threshold(p, rbar):
    rp = rbar / D(p)
    rc_star = (1 - p["c"] * ((1 + p["delta"]) * (1 - p["rho"] * rp) - p["lam"] * p["rho"] * rp)) / (1 + p["lam"])
    if rc_star >= 1:
        return np.inf
    if rc_star < 0:
        return 0.0
    return p["s"] * rc_star + (1 - p["s"]) * rp


def n_capped(r, p):
    return int(np.sum(p["k"] * np.asarray(r, float) / D(p) > 1))


def labels(P):
    return np.where(P >= 0.9, "candidate", np.where(P >= 0.5, "watch", "keep COD"))


def counts(P):
    lab = labels(P)
    return {"candidate": int((lab == "candidate").sum()), "watch": int((lab == "watch").sum()), "sum_P": float(P.sum())}


def policy_curve(cells, p, norm):
    c = cells.sort_values("r", ascending=False, kind="stable").reset_index(drop=True)
    rc, rp = rates(c["r"], p)
    f = 1000 / norm
    cod = p["s"] * c["n_pos"]
    out = pd.DataFrame({
        "cell": c["cell"], "r": c["r"],
        "cod_switched": np.cumsum(cod) * f,
        "rto_cost_avoided_m": np.cumsum(cod * p["lam"] * (rc - p["c"] * p["rho"] * rp)) * f,
        "delivered_gmv_lost_rs": np.cumsum(cod * c["vbar"] * ((1 - rc) - p["c"] * (1 - p["rho"] * rp))) * f,
        "net_change_m": np.cumsum(cod * net_per_cod(c["r"], p)) * f,
        "placed_gmv_lost_rs": np.cumsum((1 - p["c"]) * cod * c["vbar"]) * f,
    })
    return out.round(4).to_dict(orient="list")


def mixture_var(vals, probs):
    v, q = np.asarray(vals, float), np.asarray(probs, float)
    assert abs(q.sum() - 1) < 1e-9
    m = np.sum(q * v)
    return float(np.sum(q * (v - m) ** 2))


def power(r, p, alpha, arms, daily, branch, kappa, m_p, pconv=1.0):
    rc, rp = (float(v) for v in rates(r, p))
    s, c, lam, dl, rho = p["s"], p["c"], p["lam"], p["delta"], p["rho"]
    ctrl_v = [0, 1, -lam, 1 + dl, -lam]
    ctrl_q = [1 - pconv, pconv * s * (1 - rc), pconv * s * rc, pconv * (1 - s) * (1 - rp), pconv * (1 - s) * rp]
    var0 = mixture_var(ctrl_v, ctrl_q)
    po_v = [0, 1 + dl, -lam, 0, 1 + dl, -lam]
    po_q = [1 - pconv, pconv * (1 - s) * (1 - rp), pconv * (1 - s) * rp,
            pconv * s * (1 - c), pconv * s * c * (1 - rho * rp), pconv * s * c * rho * rp]
    var1 = mixture_var(po_v, po_q)
    z = stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(0.80)
    out = {"branch": branch, "r": r, "alpha": alpha, "arms": arms, "daily_orders": daily, "p": pconv,
           "var_control": var0, "var_prepaid_only": var1, "by_delta_c": {}}
    if branch == "A":
        dmin = 0.05 * pconv
        n = z ** 2 * (2 * var0) / dmin ** 2
        out["by_delta_c"]["fee_mde_0.05m"] = {"delta_min": dmin, "n_per_arm": int(np.ceil(n)),
                                              "days": arms * n / (daily / pconv)}
    else:
        for dc in (0.05, 0.10, 0.20):
            dmin = pconv * s * dc * ((1 + dl) * (1 - rho * rp) - lam * rho * rp)
            n = z ** 2 * (var0 + var1) / dmin ** 2
            out["by_delta_c"][str(dc)] = {"delta_min": dmin, "n_per_arm": int(np.ceil(n)),
                                          "days": arms * n / (daily / pconv)}
    main = out["by_delta_c"]["fee_mde_0.05m" if branch == "A" else "0.1"]
    mult = 1 + (m_p - 1) / (kappa + 1)
    out.update(main_days=main["days"], impractical_over_90_days=bool(main["days"] > 90), pincode_cluster_m_p=m_p,
               pincode_cluster_multiplier_lower_bound=mult, n_per_arm_pincode_cluster_lower_bound=int(np.ceil(main["n_per_arm"] * mult)))
    return out


def main():
    C.check_hashes()
    res = json.loads(C.RESULTS.read_text(encoding="utf-8"))
    s5, s6 = res["section5"], res["section6"]
    orders = C.load_orders()
    dt = pd.read_csv(OUT / "districts.csv")
    bz = np.load(OUT / "boot_main.npz")
    boot = {"kappa": bz["kappa"], "mu": bz["mu"]}
    cells5 = pd.read_csv(OUT / "may_cells.csv", keep_default_na=False)
    rbar = s6["national_rate_apr_may"]

    # ---------- thresholds ----------
    T = rd_star(BASE)
    thr = {"r_bar": rbar, "D": D(BASE), "r_d_star": T, "r_c_at_threshold": float(rates(T, BASE)[0]),
           "r_p_at_threshold": float(rates(T, BASE)[1]),
           "r_d_star_range_ends": {k: rd_star(p) for k, p in ends()},
           "constant_prepaid_threshold": constant_prepaid_threshold(BASE, rbar)}

    # ---------- labels before the test ----------
    named = dt[dt["n"] >= 30].reset_index(drop=True)
    P = C.tail_prob(named, boot, T)
    lab = labels(P)
    named = named.assign(P=P, label=lab)
    detail = []
    for i, r in named[named["label"] != "keep COD"].iterrows():
        rob = {k: bool(C.tail_prob(named.iloc[[i]], boot, rd_star(p))[0] >= 0.9) for k, p in ends()}
        detail.append({"state": r["state"], "district": r["district"], "n": int(r["n"]), "y": int(r["y"]),
                       "post_mean": float(r["post_mean"]), "P": float(r["P"]), "label": r["label"],
                       "c_star": c_star(r["post_mean"], BASE), "P_ge_0.9_at_range_ends": rob})
    lab_out = {"threshold": T, **counts(P), "named": int(len(named)), "candidate_and_watch": detail,
               "note": "Labels are conservative: high precision, low recall at these volumes (section 7)."}
    named[["state", "district", "n", "y", "post_mean", "P", "label"]].to_csv(OUT / "named_districts.csv", index=False)

    # ---------- policy curve cells ----------
    known = orders[orders["state"] != "UNKNOWN"]
    norm = len(known)
    pos = known[known["value"] > 0]
    key_named = set(zip(named["state"], named["district"]))
    post = dict(zip(zip(dt["state"], dt["district"]), dt["post_mean"]))
    mu_g = s6["mu_g"]
    grp = lambda s: s if s in C.STATES18 else "Other"  # noqa: E731
    o = known.assign(r_order=[post.get((s, d), mu_g[grp(s)]) if isinstance(d, str) else mu_g[grp(s)]
                              for s, d in zip(known["state"], known["district"])],
                     cell=[f"{s}|{d}" if isinstance(d, str) and (s, d) in key_named else f"{s}|(rest)"
                           for s, d in zip(known["state"], known["district"])])
    cells = o.groupby("cell").agg(r=("r_order", "mean")).reset_index()
    pc = o[o["value"] > 0].groupby("cell").agg(n_pos=("value", "size"), vbar=("value", "mean")).reset_index()
    cells = cells.merge(pc, on="cell", how="left").fillna({"n_pos": 0, "vbar": 0})
    curves = {"base": policy_curve(cells, BASE, norm)} | {k: policy_curve(cells, p, norm) for k, p in ends()}

    # ---------- tornado and band break-even c ----------
    w, y5, n5 = cells5["w"].to_numpy(float), cells5["y"].to_numpy(float), cells5["n"].to_numpy(float)
    r_band = float(np.sum(w * y5) / np.sum(w * n5))
    r_lb = s5["lift_ci95"][0] * s5["may_overall_rate"]
    r_tor = r_band if s5["passed"] else s5["may_overall_rate"]
    tornado = {"population": "top-risk band" if s5["passed"] else "all Easy Ship orders", "r": r_tor,
               "base_net_per_1000": 1000 * BASE["s"] * float(net_per_cod(r_tor, BASE)),
               "swings": {k: 1000 * p["s"] * float(net_per_cod(r_tor, p)) for k, p in ends()},
               "break_even_c": c_star(r_tor, BASE),
               "band": {"point": {"r": r_band, "net_per_1000": 1000 * BASE["s"] * float(net_per_cod(r_band, BASE)),
                                  "break_even_c": c_star(r_band, BASE),
                                  "label": "conditional on passing; optimistic when the pass is marginal (band rate "
                                           "and net change biased upward, break-even c biased downward)"},
                        "lower_bound_version": {"r": r_lb, "net_per_1000": 1000 * BASE["s"] * float(net_per_cod(r_lb, BASE)),
                                                "break_even_c": c_star(r_lb, BASE)}}}
    cand = named[named["label"] == "candidate"]
    if len(cand):
        r_c = float(np.sum(cand["n"] * cand["post_mean"]) / cand["n"].sum())
        tornado["candidate_set"] = {"r": r_c, "in_sample": True,
                                    "base_net_per_1000": 1000 * BASE["s"] * float(net_per_cod(r_c, BASE)),
                                    "swings": {k: 1000 * p["s"] * float(net_per_cod(r_c, p)) for k, p in ends()}}

    rc_b, rp_b = (float(v) for v in rates(r_tor, BASE))
    fee_disc = {"r": r_tor, "illustrative": True, "a_star": {}, "g_star": {}}
    for f in (0.05, 0.10, 0.20):
        den = (1 + f) * (1 - rc_b) - BASE["lam"] * rc_b
        a = f * (1 - rc_b) / den if den > 0 else np.inf
        fee_disc["a_star"][str(f)] = 1.0 if (den <= 0 or a > 1) else a
    for d in (0.05, 0.10, 0.20):
        den = BASE["s"] * ((1 + BASE["delta"] - d) * (1 - rp_b) - BASE["lam"] * rp_b - 1 + rc_b * (1 + BASE["lam"]))
        gs = (1 - BASE["s"]) * d * (1 - rp_b) / den if den > 0 else np.inf
        fee_disc["g_star"][str(d)] = "the discount never pays" if (den <= 0 or gs > 1) else gs

    # ---------- section 8: power ----------
    band_d = set((s, d) for s, d, ww in zip(cells5["state"], cells5["cdistrict"], w) if ww > 0 and d)
    if s5["passed"]:
        pop_d = band_d | set(zip(named.loc[named["label"] != "keep COD", "state"],
                                 named.loc[named["label"] != "keep COD", "district"]))
        in_pop = [(s, d) in pop_d for s, d in zip(orders["state"], orders["district"])]
        pop = orders[in_pop]
        r_pow = float(pop.loc[pop["period"] == "may", "rto"].mean())
        branch, alpha, arms = "B", 0.05 / 3, 4
    else:
        pop, r_pow, branch, alpha, arms = orders, s5["may_overall_rate"], "A", 0.05, 2
    pin_n = pop.groupby("pin").size()
    m_p = float((pin_n ** 2).sum() / pin_n.sum())
    pw = power(r_pow, BASE, alpha, arms, len(pop) / DAYS, branch, s6["kappa"], m_p)
    pw["population_orders_apr_may"] = int(len(pop))

    # ---------- section 9: sensitivity checks ----------
    lift_main = {"lift": s5["lift"], "ci95": s5["lift_ci95"], "passed": s5["passed"], "rerun": False}
    keys = named[["state", "district"]]

    def named_counts(dtk, bk):
        """Counts over the MAIN named districts (April-May n >= 30), refit on the check's data."""
        sub = keys.merge(dtk.drop(columns=["P", "label"], errors="ignore"), on=["state", "district"], how="left")
        miss = int(sub["n"].isna().sum())
        sub = sub.dropna(subset=["n"]).reset_index(drop=True)
        sub["g"] = sub["g"].astype(int)
        own = dtk[dtk["n"] >= 30].reset_index(drop=True)
        return {**counts(C.tail_prob(sub, bk, T)), "named_missing": miss,
                "descriptive_own_window_named": {"named": int(len(own)), **counts(C.tail_prob(own, bk, T))}}

    def diag(fk, bk):
        return {"kappa": fk["kappa"], "kappa_on_bound": fk["kappa_on_bound"], "on_bound": fk["on_bound"],
                "success": fk["success"], "all_fits": fk["all_fits"], "boot_non_converged": bk["non_converged"],
                "boot_on_bound": bk["on_bound"], "boot_kappa_on_bound": bk["kappa_on_bound"]}

    sens = {}
    oj = C.load_orders(june=True)
    dtj, fj, bj = C.fit_window(oj)
    sens["1_include_june"] = {"lift": lift_main, **named_counts(dtj, bj), "fit": diag(fj, bj), "orders": int(len(oj))}
    for key, kw in (("2_narrow_rto", {"narrow": True}), ("4_pincode_ambiguity", {"drop_ambiguous": True})):
        ok = C.load_orders(**kw)
        s5k, _ = C.run_section5(ok, with_descriptives=False)
        dtk, fk, bk = C.fit_window(ok)
        sens[key] = {"lift": {"lift": s5k["lift"], "ci95": s5k["lift_ci95"], "passed": s5k["passed"], "rerun": True,
                              "G_band": s5k["G_band"], "april_fit": s5k["april_fit"]},
                     **named_counts(dtk, bk), "fit": diag(fk, bk), "orders": int(len(ok))}
    Tc = constant_prepaid_threshold(BASE, rbar)
    rp3 = rbar / D(BASE)
    rcd = (named["post_mean"] - (1 - BASE["s"]) * rp3) / BASE["s"]
    sens["3_constant_prepaid"] = {"lift": lift_main, "threshold": Tc, **counts(C.tail_prob(named, boot, Tc)),
                                  "r_cd_truncated_at_0": int((rcd < 0).sum()), "r_cd_capped_at_1": int((rcd > 1).sum())}
    st = known.groupby("group").agg(y=("rto", "sum"), n=("rto", "size")).reindex(sorted(C.GROUPS)).reset_index()
    st["g"] = 0
    fs = C.fit_bb(st["y"].to_numpy(float), st["n"].to_numpy(float), st["g"].to_numpy(), 1)
    bs = C.bootstrap_bb(st["y"].to_numpy(float), st["n"].to_numpy(float), st["g"].to_numpy(), 1)
    Ps = C.tail_prob(st, bs, T)
    st["post_mean"] = (st["y"] + fs["kappa"] * fs["mu"][0]) / (st["n"] + fs["kappa"])
    pcs = pos.groupby("group").agg(n_pos=("value", "size"), vbar=("value", "mean")).reset_index()
    scells = st.rename(columns={"group": "cell", "post_mean": "r"})[["cell", "r"]].merge(
        pcs.rename(columns={"group": "cell"}), on="cell", how="left").fillna(0)
    sens["5_state_level"] = {"lift": lift_main, "fit": diag(fs, bs), "kappa": fs["kappa"], "kappa_on_bound": fs["kappa_on_bound"],
                             "national_mu": float(fs["mu"][0]), **counts(Ps),
                             "states": {g: {"P": float(p), "label": str(l)} for g, p, l in zip(st["group"], Ps, labels(Ps))},
                             "policy_curve_base": policy_curve(scells, BASE, norm)}
    Tmix = np.array([rd_star(dict(BASE, s=0.90)) if (s, d) in band_d else T for s, d in zip(named["state"], named["district"])])
    sens["6_cod_mix"] = {"lift": lift_main, **counts(C.tail_prob(named, boot, Tmix)),
                         "band_named_districts_at_s_0.9": int(sum((s, d) in band_d for s, d in zip(named["state"], named["district"])))}

    thr["r_c_capped"] = {"named_base": n_capped(named["post_mean"], BASE),
                         "named_range_ends": {k: n_capped(named["post_mean"], q) for k, q in ends()},
                         "curve_cells": {k: n_capped(cells["r"], q) for k, q in [("base", BASE), *ends()]}}
    C.write_results("section7", {"inputs": {"base": BASE, "ranges": RANGES}, "thresholds": thr, "labels": lab_out,
                                 "policy_curve": {"normaliser_orders": norm, "unknown_left_out": int(len(orders) - norm),
                                                  "curves": curves},
                                 "tornado": tornado, "fee_discount_break_evens": fee_disc})
    C.write_results("section8_power", pw)
    C.write_results("section9_sensitivity", sens)

    print(("SYNTHETIC OUTCOMES (seed %s) - not real results\n" % C.SYNTHETIC) if C.SYNTHETIC else "", end="")
    print(f"r_bar {rbar:.4f}; r_d* {T:.4f} (c-side: r_c {thr['r_c_at_threshold']:.4f}); constant-prepaid threshold {thr['constant_prepaid_threshold']:.4f}")
    print(f"Labels: {lab_out['candidate']} candidate, {lab_out['watch']} watch of {lab_out['named']} named; sum P_d {lab_out['sum_P']:.2f}")
    fmt = lambda v: v if isinstance(v, str) else round(v, 3)  # noqa: E731
    print(f"Band break-even c: point {fmt(tornado['band']['point']['break_even_c'])} (r {r_band:.4f}), "
          f"lower-bound version {fmt(tornado['band']['lower_bound_version']['break_even_c'])} (r {r_lb:.4f})")
    print(f"Tornado ({tornado['population']}): r {r_tor:.4f}, base net per 1,000 {tornado['base_net_per_1000']:.1f} m")
    mainp = pw["by_delta_c"]["fee_mde_0.05m" if branch == "A" else "0.1"]
    print(f"Power branch {branch}: n per arm {mainp['n_per_arm']:,}, days {mainp['days']:.0f} (impractical: {pw['impractical_over_90_days']})")
    for k, v in sens.items():
        print(f"  {k}: lift {v['lift']['lift']:.3f} ({'rerun' if v['lift']['rerun'] else 'main'}), "
              f"candidate {v['candidate']}, watch {v['watch']}")
    print(f"Wrote {C.RESULTS.name}")


if __name__ == "__main__":
    main()
