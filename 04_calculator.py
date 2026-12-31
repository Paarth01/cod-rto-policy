"""Build COD_Calculator.xlsx (ANALYSIS_PLAN.md section 10): inputs as blue cells, the district table, the policy
curve and the tornado, all as live formulas over pasted results from 02_rto.py and 03_policy.py.

Usage:  python -I 04_calculator.py            build the workbook (formulas only; Excel computes on open)
        python -I 04_calculator.py --check    after Excel has recalculated and saved it: at the base inputs,
                                              compare the values listed in CHECKED with results.json and with
                                              a point-fit recomputation; stop on any mismatch
If the workbook and the scripts disagree, the scripts win.
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference, ScatterChart, Series
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.text import RichText
from openpyxl.drawing.line import LineProperties
from openpyxl.drawing.text import CharacterProperties, Font as DFont, Paragraph, ParagraphProperties
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.utils.indexed_list import IndexedList
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves the script's folder off sys.path
import common as C  # noqa: E402

OUT, XLSX = C.HERE / "out", C.HERE / "COD_Calculator.xlsx"
R = json.loads((C.HERE / "results.json").read_text(encoding="utf-8"))
assert R["versions"]["synthetic_seed"] is None, "results.json is from a synthetic run"
S5, S6, S7, PW = R["section5"], R["section6"], R["section7"], R["section8_power"]
BASE, RANGES = S7["inputs"]["base"], S7["inputs"]["ranges"]

# ---------- styles (legend on the About sheet) ----------
A = "Arial"
FONTS = {"base": Font(name=A, size=10), "bold": Font(name=A, size=10, bold=True),
         "title": Font(name=A, size=13, bold=True), "head": Font(name=A, size=10, bold=True),
         "input": Font(name=A, size=10, color="0000FF"), "pasted": Font(name=A, size=10, color="0000FF"),
         "formula": Font(name=A, size=10), "link": Font(name=A, size=10, color="008000"),
         "note": Font(name=A, size=9, italic=True, color="595959")}
FILLS = {"input": PatternFill("solid", fgColor="FFFF00"), "pasted": PatternFill("solid", fgColor="EDEDED"),
         "head": PatternFill("solid", fgColor="D9E1F2")}
HIT = PatternFill(bgColor="F8CBAD")  # conditional formats read bgColor
PCT1, PCT2, R3, R4, INT, RS = "0.0%", "0.00%", "0.000", "0.0000", "#,##0", '"₹"#,##0'
TPCT = '[>=1]"never pays";0.00%'  # r_d* stores 1 for "never pays" (BETADIST needs a number); no rate exceeds 1
CHECKED = ("Threshold (D, r_d*, r_c and r_p at r_d*, the constant-prepaid threshold, r_d* at each range end), Tornado, "
           "the Fee & discount grid, Test size (both variances, delta_min, customers per arm, days, the over-90-days flag, "
           "the cluster multiplier and cluster n) and the cumulative Policy curve against results.json; Districts live P "
           "and the live candidate and watch counts against a point-fit recomputation in Python; Districts posterior "
           "means against out/named_districts.csv when out/ exists; and every sheet for Excel errors")
LABEL = {"s": "s (COD share)", "k": "k (COD ÷ prepaid RTO)", "c": "c (prepaid conversion)", "lam": "λ (RTO loss ÷ m)",
         "delta": "δ (COD cost − gateway fee, ÷ m)", "rho": "ρ (forced-prepay RTO ratio)"}
LINK = re.compile(r"='[^']+'!\$?[A-Z]+\$?\d+")  # a pure link to another sheet


def put(ws, row, col, value, kind=None, fmt=None):
    if kind is None:
        is_f = isinstance(value, str) and value.startswith("=")
        kind = ("link" if LINK.fullmatch(value) else "formula") if is_f else "base"
    c = ws.cell(row=row, column=col, value=value)
    c.font = FONTS[kind]
    if kind in FILLS:
        c.fill = FILLS[kind]
    if kind == "head":
        c.alignment = Alignment(wrap_text=True, vertical="top")
    if fmt:
        c.number_format = fmt
    return c


def note(ws, row, text, ncols):
    put(ws, row, 1, text, "note").alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    width = sum(ws.column_dimensions[get_column_letter(j)].width for j in range(1, ncols + 1))
    ws.row_dimensions[row].height = 12 * math.ceil(len(text) / (width * 1.1)) + 3


def heads(ws, row, col, labels):
    lines = 1
    for j, h in enumerate(labels):
        put(ws, row, col + j, h, "head")
        lines = max(lines, math.ceil(len(h) / max(ws.column_dimensions[get_column_letter(col + j)].width - 1, 1)))
    ws.row_dimensions[row].height = 13 * lines + 2


def widths(ws, w):
    for j, x in enumerate(w, start=1):
        ws.column_dimensions[get_column_letter(j)].width = x


def arial(ch):
    """Arial text and light gridlines on a chart (openpyxl writes none, so Excel falls back to Calibri)."""
    cp = lambda b=False: CharacterProperties(latin=DFont(typeface=A), sz=900, b=b)  # noqa: E731
    rich = lambda: RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=cp()), endParaRPr=cp())])  # noqa: E731
    for t in (ch.title, ch.x_axis.title, ch.y_axis.title):
        if t is not None:
            for para in t.tx.rich.p:
                para.pPr = ParagraphProperties(defRPr=cp(True))
    ch.x_axis.txPr, ch.y_axis.txPr = rich(), rich()
    for ax in (ch.x_axis, ch.y_axis):
        if ax.majorGridlines is not None:
            ax.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill="D9D9D9"))
    if ch.legend is not None:
        ch.legend.txPr = rich()


def point_P(y, n, mu, T):
    """Live P as the Districts sheet computes it: the point fit (κ̂, μ_g) only, no bootstrap."""
    return stats.beta.sf(min(T, 1), y + S6["kappa"] * mu, n - y + S6["kappa"] * (1 - mu))


def labels(P):
    return np.where(P >= 0.9, "candidate", np.where(P >= 0.5, "watch", "keep COD"))


def name(wb, nm, ws, row, col):
    wb.defined_names[nm] = DefinedName(nm, attr_text=f"'{ws.title}'!${get_column_letter(col)}${row}")


# ---------- formula builders (section 7), with one input optionally swapped for another cell ----------
NAMES = {"s": "s_cod", "k": "k_ratio", "c": "c_conv", "lam": "lam", "delta": "dlt", "rho": "rho"}


def P(**sub):
    return {**NAMES, **sub}


def f_D(p):
    return f"({p['s']}*{p['k']}+1-{p['s']})"


def f_Q(p):
    return f"((1+{p['lam']})*{p['k']}-{p['c']}*{p['rho']}*(1+{p['delta']}+{p['lam']}))"


def f_rdstar(p):
    """r_d*: 1 stands for 'never pays' (Q <= 0), 0 for 'always pays'; any rate is <= 1, so P(r > 1) = 0."""
    return (f"IF({f_Q(p)}<=0,1,IF({p['c']}*(1+{p['delta']})>=1,0,"
            f"{f_D(p)}*(1-{p['c']}*(1+{p['delta']}))/{f_Q(p)}))")


def f_rc(r, p):
    return f"MIN({p['k']}*{r}/{f_D(p)},1)"


def f_rp(r, p):
    return f"({r}/{f_D(p)})"


def f_net(r, p):
    """Net change per COD order switched to prepaid-only, in units of m (section 7)."""
    rc, rp = f_rc(r, p), f_rp(r, p)
    return (f"((1+{p['lam']})*({rc}-{p['c']}*{p['rho']}*{rp})-(1-{p['c']})"
            f"+{p['c']}*{p['delta']}*(1-{p['rho']}*{rp}))")


def f_cstar(r, p):
    num = f"(1-{f_rc(r, p)}*(1+{p['lam']}))"
    den = f"((1+{p['delta']})*(1-{p['rho']}*{f_rp(r, p)})-{p['lam']}*{p['rho']}*{f_rp(r, p)})"
    return (f'IF({num}<=0,0,IF({den}<=0,"prepaid-only never pays",'
            f'IF({num}/{den}>=1,"prepaid-only never pays",{num}/{den})))')


def headline():
    pct = lambda v: v if isinstance(v, str) else f"{v:.0%}"  # noqa: E731
    lo, hi = S5["lift_ci95"]
    lab, band = S7["labels"], S7["tornado"]["band"]
    first = ("April 2022 estimates ranked May 2022 orders better than chance" if S5["passed"] else
             "A band lift large enough to detect at these volumes was not shown")
    return (f"{first}: the 20% of May orders in the places April scored riskiest had {S5['lift']:.2f}× the May RTO "
            f"rate (95% interval {lo:.2f}–{hi:.2f}; {S5['G_band']} band cells; "
            f"{'passed' if S5['passed'] else 'failed'}). In that band, prepaid-only pays only if at least "
            f"{pct(band['point']['break_even_c'])} of COD buyers would complete a prepaid checkout "
            f"({pct(band['lower_bound_version']['break_even_c'])} in the lower-bound version; the point version is "
            f"conditional on passing). The break-even district RTO rate is {S7['thresholds']['r_d_star']:.1%}, about "
            f"{S7['thresholds']['r_d_star'] / S6['national_rate_apr_may']:.1f}× the national rate; "
            f"{lab['candidate']} candidate and {lab['watch']} watch districts of {lab['named']} named "
            f"(ΣP = {lab['sum_P']:.2f}). The labels are conservative (high precision, low recall at these volumes), "
            "and no district is restricted from this data alone.")


# ---------- policy-curve cells: recomputed exactly as in 03_policy.py, then checked against results.json ----------
def curve_cells():
    orders = C.load_orders()
    dt = pd.read_csv(OUT / "districts.csv")
    named = dt[dt["n"] >= 30]
    key_named = set(zip(named["state"], named["district"]))
    known = orders[orders["state"] != "UNKNOWN"]
    post = dict(zip(zip(dt["state"], dt["district"]), dt["post_mean"]))
    mu_g = S6["mu_g"]
    grp = lambda s: s if s in C.STATES18 else "Other"  # noqa: E731
    o = known.assign(r_order=[post.get((s, d), mu_g[grp(s)]) if isinstance(d, str) else mu_g[grp(s)]
                              for s, d in zip(known["state"], known["district"])],
                     cell=[f"{s}|{d}" if isinstance(d, str) and (s, d) in key_named else f"{s}|(rest)"
                           for s, d in zip(known["state"], known["district"])])
    cells = o.groupby("cell").agg(r=("r_order", "mean")).reset_index()
    pc = o[o["value"] > 0].groupby("cell").agg(n_pos=("value", "size"), vbar=("value", "mean")).reset_index()
    cells = cells.merge(pc, on="cell", how="left").fillna({"n_pos": 0, "vbar": 0})
    cells = cells.sort_values("r", ascending=False, kind="stable").reset_index(drop=True)
    ref = S7["policy_curve"]["curves"]["base"]
    assert list(cells["cell"]) == ref["cell"], "policy-curve cells differ from results.json"
    return cells, len(known)


def build():
    wb = Workbook()
    wb._fonts = IndexedList([Font(name=A, size=10)])
    wb._named_styles["Normal"].font = Font(name=A, size=10)
    sheets = ["About", "Inputs", "Threshold", "Districts", "Policy curve", "Tornado", "Fee & discount",
              "Test size", "From script"]
    wb.active.title = sheets[0]
    for s in sheets[1:]:
        wb.create_sheet(s)
    AB, IN, TH, DI, PC, TO, FD, TS, FS = (wb[s] for s in sheets)

    # ---------- From script: every pasted value ----------
    widths(FS, [70, 22, 90])
    put(FS, 1, 1, "Values pasted from results.json (02_rto.py, 03_policy.py)", "title")
    heads(FS, 3, 1, ["Item", "Value", "Source key in results.json, and meaning"])
    lb = S5["lift_ci95"][0]
    pasted = [
        ("rbar", "National April–May RTO rate (r̄)", S6["national_rate_apr_may"], PCT2, "section6.national_rate_apr_may"),
        ("kappa_fit", "κ̂, April–May beta-binomial fit", S6["kappa"], "0.0", "section6.kappa"),
        ("may_rate", "May overall RTO rate", S5["may_overall_rate"], PCT2, "section5.may_overall_rate"),
        ("r_band", "Top-risk band May RTO rate (point)", S5["band_rate"], PCT2, "section5.band_rate"),
        ("lift_lo", "Lift, 2.5th percentile", lb, R3, "section5.lift_ci95[0]"),
        ("s5_passed", "Section 5 passed (1 = yes)", int(S5["passed"]), "0", "section5.passed"),
        ("norm_orders", "Resolved in-scope orders excluding UNKNOWN (policy-curve normaliser)",
         S7["policy_curve"]["normaliser_orders"], INT, "section7.policy_curve.normaliser_orders"),
        ("pow_r", "Test population May RTO rate", PW["r"], PCT2, "section8_power.r"),
        ("pow_daily", "Test population resolved orders per day (Apr–May)", PW["daily_orders"], "0.0",
         "section8_power.daily_orders"),
        ("pow_arms", "Arms in the test", PW["arms"], "0", "section8_power.arms"),
        ("pow_alpha", "Two-sided α per comparison", PW["alpha"], R4, "section8_power.alpha"),
        ("m_p", "Order-weighted mean orders per pincode (population)", PW["pincode_cluster_m_p"], R3,
         "section8_power.pincode_cluster_m_p"),
    ]
    r = 4
    for nm, label, val, fmt, key in pasted:
        put(FS, r, 1, label)
        put(FS, r, 2, val, "pasted", fmt)
        put(FS, r, 3, key, "note")
        name(wb, nm, FS, r, 2)
        r += 1
    put(FS, r, 1, "Section 5 lift (95% interval)")
    put(FS, r, 2, f"{S5['lift']:.3f} ({S5['lift_ci95'][0]:.3f}–{S5['lift_ci95'][1]:.3f})", "pasted")
    put(FS, r, 3, "section5.lift, section5.lift_ci95; G_band " + str(S5["G_band"]), "note")
    r += 2
    put(FS, r, 1, "Code and plan fingerprints (SHA-256, as recorded in results.json)", "bold")
    for f, h in R["versions"]["sha256"].items():
        r += 1
        put(FS, r, 1, f)
        put(FS, r, 2, h[:16] + "…", "pasted")
        put(FS, r, 3, h, "note")
    r += 2
    note(FS, r, "Four files (common.py, 02_rto.py, 03_policy.py, ANALYSIS_PLAN.md) were hashed with Windows (CRLF) "
                "line endings; git stores them with LF. Restore CRLF before hashing a checked-out copy.", 3)
    rlb_row = r + 2
    put(FS, rlb_row, 1, "Band rate, lower-bound version (lift 2.5th pct × May rate)")
    put(FS, rlb_row, 2, "=lift_lo*may_rate", None, PCT2)
    name(wb, "r_lb", FS, rlb_row, 2)

    # ---------- Inputs ----------
    widths(IN, [76, 12, 11, 11, 92])
    put(IN, 1, 1, "Inputs: edit the yellow cells", "title")
    note(IN, 2, "Every other sheet recomputes from these. Base values and ranges are the pre-registered ones "
                "(ANALYSIS_PLAN.md section 7); three of the inputs have no source. Contribution figures are in units "
                "of m (one delivered COD order's contribution) at these assumed inputs, not a ₹ saving.", 5)
    heads(IN, 4, 1, ["Input", "Value", "Range low", "Range high", "Meaning and source"])
    rows = [("s", "s: COD share of resolved orders", "s_cod", "Meesho: 72% of shipped orders, H1 FY26 (secondary reports). "
             "Range is an assumption: this seller's share is unknown."),
            ("k", "k: COD RTO ÷ prepaid RTO", "k_ratio", "Meesho FY25 8.2; ClickPost 7.1; Shipway 13 or more. Vendor "
             "figures, not audited."),
            ("c", "c: share of COD buyers who complete a prepaid-only checkout", "c_conv",
             "No source. The main unknown; the section-8 test measures it."),
            ("lam", "λ = L ÷ m (used if the ₹ cells below are blank)", "lam_ratio",
             "No source. L = forward + reverse shipping + handling per RTO; m = contribution of a delivered COD order."),
            ("delta", "δ = (COD collection cost − prepaid gateway fee) ÷ m (used if ₹ cells blank)", "dlt_ratio",
             "No source. The payments team supplies ₹ values."),
            ("rho", "ρ: RTO of buyers forced to prepay ÷ the district's prepaid RTO", "rho",
             "Assumption: forced switchers may refuse or fail delivery more often.")]
    pos = {}
    for i, (key, label, nm, src) in enumerate(rows):
        rr = 5 + i
        put(IN, rr, 1, label)
        put(IN, rr, 2, BASE[key], "input", R3)
        put(IN, rr, 3, RANGES[key][0], "input", R3)
        put(IN, rr, 4, RANGES[key][1], "input", R3)
        put(IN, rr, 5, src, "note")
        name(wb, nm, IN, rr, 2)
        pos[key] = rr
    put(IN, 12, 1, "Optional ₹ values (leave blank to use the ratios above)", "bold")
    rs_rows = [("m_rs", "m: contribution of a delivered COD order (₹)"), ("L_rs", "L: loss on an RTO (₹)"),
               ("codcost_rs", "COD collection cost per delivered order (₹)"),
               ("gw_rs", "Prepaid gateway fee per delivered order (₹)")]
    for i, (nm, label) in enumerate(rs_rows):
        put(IN, 13 + i, 1, label)
        put(IN, 13 + i, 2, None, "input", RS)
        name(wb, nm, IN, 13 + i, 2)
    for rr, nm, sym, need, from_rs in ((18, "lam", "λ", ("m_rs", "L_rs"), "L_rs/m_rs"),
                                       (19, "dlt", "δ", ("m_rs", "codcost_rs", "gw_rs"), "(codcost_rs-gw_rs)/m_rs")):
        use_rs = f"AND({','.join(f'ISNUMBER({c})' for c in need)},N(m_rs)>0)"
        put(IN, rr, 1, f"{sym} used", "bold")
        put(IN, rr, 2, f"=IF({use_rs},{from_rs},{nm}_ratio)", None, R3)
        # flag a part-filled ₹ set, which would otherwise fall back to the ratio silently
        put(IN, rr, 3, f'=IF(AND(COUNT({",".join(need)})>0,NOT({use_rs})),"rupee inputs incomplete: using the ratio","")')
        name(wb, nm, IN, rr, 2)
    put(IN, 21, 1, "Fee and discount (units of m; example values, set by the payments team)", "bold")
    put(IN, 22, 1, "COD fee f")
    put(IN, 22, 2, 0.10, "input", R3)
    name(wb, "fee_f", IN, 22, 2)
    put(IN, 23, 1, "Prepaid discount d")
    put(IN, 23, 2, 0.10, "input", R3)
    name(wb, "disc_d", IN, 23, 2)
    put(IN, 25, 1, "Test settings (section 8)", "bold")
    put(IN, 26, 1, "Δc: shift in c the test must detect")
    put(IN, 26, 2, 0.10, "input", R3)
    name(wb, "delta_c", IN, 26, 2)
    put(IN, 27, 1, "p: share of randomised customers who place an order (1 = lower bound)")
    put(IN, 27, 2, 1.0, "input", R3)
    name(wb, "p_conv", IN, 27, 2)
    IN.freeze_panes = "A5"
    share = DataValidation(type="decimal", operator="between", formula1="0", formula2="1", showErrorMessage=True,
                           error="Enter a share between 0 and 1 (0.72, not 72).")
    above0 = DataValidation(type="decimal", operator="greaterThan", formula1="0", showErrorMessage=True,
                            error="Enter a value above 0.")
    pos1 = DataValidation(type="decimal", operator="between", formula1="0.0001", formula2="1", showErrorMessage=True,
                          error="Enter a value above 0 and at most 1.")
    nonneg = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", showErrorMessage=True,
                            error="Enter 0 or more.")
    # warnings, not stops: with a small m these ratios can legitimately leave the usual range
    lam_w = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", showErrorMessage=True,
                           errorStyle="warning", error="λ = L ÷ m should be 0 or more.")
    dlt_w = DataValidation(type="decimal", operator="between", formula1="-1", formula2="1", showErrorMessage=True,
                           errorStyle="warning", error="Enter a fraction of m, e.g. 0.05, not 5.")
    frac_w = DataValidation(type="decimal", operator="between", formula1="0", formula2="1", showErrorMessage=True,
                            errorStyle="warning", error="Enter a fraction of m, e.g. 0.10, not 10.")
    for dv in (share, above0, pos1, nonneg, lam_w, dlt_w, frac_w):
        IN.add_data_validation(dv)
    for key, dv in (("s", pos1), ("c", share), ("k", above0), ("rho", above0), ("lam", lam_w), ("delta", dlt_w)):
        dv.add(f"B{pos[key]}:D{pos[key]}")
    pos1.add("B26:B27")
    above0.add("B13")  # m divides every ₹ ratio
    nonneg.add("B14:B16")
    frac_w.add("B22:B23")

    # ---------- Threshold ----------
    widths(TH, [58, 14, 70])
    put(TH, 1, 1, "Break-even district RTO rate (section 7, main parametrisation)", "title")
    th = [("Dmix", "D = s·k + 1 − s", "=" + f_D(NAMES)[1:-1], R3, ""),
          ("Qden", "Q = (1 + λ)·k − c·ρ·(1 + δ + λ)", "=" + f_Q(NAMES)[1:-1], R3,
           "Q ≤ 0: prepaid-only never pays (the plan treats Q ≤ 0 as never paying); takes precedence over the next "
           "rule. Caveat: when c·(1 + δ) > 1 as well, switching would in fact pay in districts below "
           "D·(c·(1 + δ) − 1) ÷ (−Q)."),
          ("Tstar", "r_d*: prepaid-only pays where the district RTO rate is above this",
           "=IF(Qden<=0,1,IF(c_conv*(1+dlt)>=1,0,Dmix*(1-c_conv*(1+dlt))/Qden))", TPCT,
           'Shown as "never pays" when Q ≤ 0 (see the caveat above) or when r_d* ≥ 100%, which no district rate can '
           "exceed; 0% when c·(1 + δ) ≥ 1 (always pays)"),
          (None, "COD RTO at the threshold, r_c = min(k·r_d*/D, 1)",
           '=IF(Tstar>=1,"never pays",MIN(k_ratio*Tstar/Dmix,1))', PCT2, ""),
          (None, "Prepaid RTO at the threshold, r_p = r_d*/D", '=IF(Tstar>=1,"never pays",Tstar/Dmix)', PCT2, ""),
          (None, "Threshold ÷ national RTO rate r̄", '=IF(Tstar>=1,"never pays",Tstar/rbar)', "0.0",
           "How far above average a district must be"),
          (None, "Sensitivity (check 3): constant prepaid RTO threshold",
           "=IF(TH_rcs>=1,1,IF(TH_rcs<0,0,s_cod*TH_rcs+(1-s_cod)*rbar/Dmix))", TPCT,
           "r_p = r̄/D everywhere; r_c* below"),
          ("TH_rcs", "Sensitivity: COD break-even r_c* with r_p = r̄/D",
           "=(1-c_conv*((1+dlt)*(1-rho*rbar/Dmix)-lam*rho*rbar/Dmix))/(1+lam)", PCT2, "")]
    for i, (nm, label, f, fmt, nt) in enumerate(th):
        put(TH, 3 + i, 1, label)
        put(TH, 3 + i, 2, f, None, fmt)
        put(TH, 3 + i, 3, nt, "note").alignment = Alignment(wrap_text=True, vertical="top")
        TH.row_dimensions[3 + i].height = 12 * math.ceil(max(len(nt), 1) / 75) + 3
        if nm:
            name(wb, nm, TH, 3 + i, 2)
    put(TH, 12, 1, "r_d* at each range end (one input at a time, others at the Inputs values)", "bold")
    heads(TH, 13, 1, ["Input and end", "r_d*", "Input value at that end"])
    rr = 14
    for key in RANGES:
        for j, end in enumerate(("low", "high")):
            ref = f"'Inputs'!${get_column_letter(3 + j)}${pos[key]}"
            put(TH, rr, 1, f"{LABEL[key]}, {end}")
            put(TH, rr, 2, "=" + f_rdstar(P(**{key: ref})), None, TPCT)
            put(TH, rr, 3, f"={ref}", None, R3)
            rr += 1

    # ---------- Districts ----------
    named = pd.read_csv(OUT / "named_districts.csv")
    dt = pd.read_csv(OUT / "districts.csv")
    named = named.merge(dt[["state", "district", "mu_g", "g"]], on=["state", "district"], how="left")
    named = named.sort_values("post_mean", ascending=False, kind="stable").reset_index(drop=True)
    # live P (point fit) vs the pre-registered bootstrap average, at the base inputs and at each range end
    bz = np.load(OUT / "boot_main.npz")
    boot = {"kappa": bz["kappa"], "mu": bz["mu"]}
    yy, nn, mu = (named[c].to_numpy(float) for c in ("y", "n", "mu_g"))
    gap, lab_pt, lab_bt = {}, {}, {}
    for key, T in {"base": S7["thresholds"]["r_d_star"], **S7["thresholds"]["r_d_star_range_ends"]}.items():
        pb, pp = C.tail_prob(named, boot, T), point_P(yy, nn, mu, T)
        gap[key], lab_pt[key], lab_bt[key] = np.abs(pb - pp).max(), labels(pp), labels(pb)
    worst = max((k for k in gap if k != "base"), key=gap.get)
    wk, wend = worst.rsplit("_", 1)
    wval = RANGES[wk][1 if wend == "high" else 0]
    cnt = lambda lab: f"{(lab == 'candidate').sum()} candidate / {(lab == 'watch').sum()} watch"  # noqa: E731
    gap_txt = (f"At the base inputs the gap is at most about {gap['base']:.2f}; at the pre-registered range ends it "
               f"reaches about {gap[worst]:.2f} and labels can change (at {LABEL[wk].split()[0]} = {wval:g}: "
               f"{cnt(lab_pt[worst])} by the point fit against {cnt(lab_bt[worst])} with the pre-registered "
               f"bootstrap average; {(lab_pt[worst] != lab_bt[worst]).sum()} of {len(named)} labels differ). The "
               "dashboard uses the pre-registered bootstrap average and is the reference for live labels.")
    widths(DI, [26, 26, 10, 8, 9, 9, 10, 11, 12, 10, 10, 12, 12, 14, 12])
    put(DI, 1, 1, "Named districts (123; at least 30 resolved April–May orders)", "title")
    note(DI, 2, "Blue-on-grey columns are pasted from the analysis. 'Pre-registered' columns are the official labels "
                "(P averaged over 1,000 bootstrap fits at the base inputs). 'Live' columns recompute at the Inputs "
                "values using the point fit only (no uncertainty in κ or μ_g), so live P differs from the "
                f"pre-registered bootstrap-averaged P. {gap_txt} "
                "Labels: candidate P ≥ 0.9, watch 0.5–0.9, keep COD below 0.5. No district is restricted from this "
                "data alone (section 7).", 15)
    put(DI, 3, 1, "Live candidate / watch count")
    hdr = 6
    first, last = hdr + 1, hdr + len(named)
    put(DI, 3, 3, f'=COUNTIF($L${first}:$L${last},"candidate")', None, "0")
    put(DI, 3, 4, f'=COUNTIF($L${first}:$L${last},"watch")', None, "0")
    put(DI, 4, 1, "Pre-registered candidate / watch count; ΣP")
    put(DI, 4, 3, S7["labels"]["candidate"], "pasted", "0")
    put(DI, 4, 4, S7["labels"]["watch"], "pasted", "0")
    put(DI, 4, 5, S7["labels"]["sum_P"], "pasted", R3)
    heads(DI, hdr, 1, ["State", "District", "Resolved orders n", "RTO y", "Raw rate", "Group mean μ_g",
                       "Posterior mean", "Pre-registered P", "Pre-registered label", "Live r_c", "Live r_p",
                       "Live label", "Live P (point fit)", "Live break-even c", "Net per COD order switched (m)"])
    for i, row in named.iterrows():
        rr = first + i
        put(DI, rr, 1, row["state"])
        put(DI, rr, 2, row["district"])
        put(DI, rr, 3, int(row["n"]), "pasted", "0")
        put(DI, rr, 4, int(row["y"]), "pasted", "0")
        put(DI, rr, 5, f"=D{rr}/C{rr}", None, PCT1)
        put(DI, rr, 6, float(row["mu_g"]), "pasted", PCT2)
        put(DI, rr, 7, f"=(D{rr}+kappa_fit*F{rr})/(C{rr}+kappa_fit)", None, PCT2)
        put(DI, rr, 8, float(row["P"]), "pasted", R4)
        put(DI, rr, 9, row["label"], "pasted")
        put(DI, rr, 10, "=" + f_rc(f"G{rr}", NAMES), None, PCT1)
        put(DI, rr, 11, "=" + f_rp(f"G{rr}", NAMES)[1:-1], None, PCT2)
        put(DI, rr, 12, f'=IF(M{rr}>=0.9,"candidate",IF(M{rr}>=0.5,"watch","keep COD"))')
        put(DI, rr, 13, f"=1-BETADIST(MIN(Tstar,1),D{rr}+kappa_fit*F{rr},C{rr}-D{rr}+kappa_fit*(1-F{rr}))", None, R4)
        put(DI, rr, 14, "=" + f_cstar(f"G{rr}", NAMES), None, R3)
        put(DI, rr, 15, "=" + f_net(f"G{rr}", NAMES), None, R3)
    DI.conditional_formatting.add(f"A{first}:O{last}", FormulaRule(formula=[f'$L{first}<>"keep COD"'], fill=HIT))
    DI.freeze_panes = DI.cell(row=first, column=3)

    # ---------- Policy curve ----------
    cells, norm = curve_cells()
    assert norm == S7["policy_curve"]["normaliser_orders"]
    widths(PC, [46, 9, 10, 10, 9, 9, 11, 11, 13, 11, 13, 12, 12, 14, 12, 14])
    put(PC, 1, 1, "Policy curve: switch COD to prepaid-only district by district, riskiest first", "title")
    note(PC, 2, "Cells: named districts at their posterior mean; each state's other districts and no-district orders "
                "as one '(rest)' cell. Columns L–P are cumulative per 1,000 resolved in-scope orders (excluding the 8 "
                "with unknown state). Contribution is in units of m and ₹ GMV uses each cell's mean order value; both "
                "are at the assumed inputs. Negative net change means switching loses money. The chart is to the right of "
                "the table (column R).", 16)
    hdr = 4
    first, last = hdr + 1, hdr + len(cells)
    heads(PC, hdr, 1, ["Cell (state|district)", "RTO rate r", "Orders with value > 0", "Mean order value (₹)",
                       "r_c", "r_p", "COD orders switched", "RTO cost avoided (m)", "Delivered GMV lost (₹)",
                       "Net change (m)", "Placed GMV lost (₹)", "Cum. COD switched /1,000",
                       "Cum. RTO cost avoided /1,000 (m)", "Cum. delivered GMV lost /1,000 (₹)",
                       "Cum. net change /1,000 (m)", "Cum. placed GMV lost /1,000 (₹)"])
    for i, row in cells.iterrows():
        rr = first + i
        put(PC, rr, 1, row["cell"])
        put(PC, rr, 2, float(row["r"]), "pasted", PCT2)
        put(PC, rr, 3, int(row["n_pos"]), "pasted", "0")
        put(PC, rr, 4, float(row["vbar"]), "pasted", RS)
        put(PC, rr, 5, "=" + f_rc(f"B{rr}", NAMES), None, PCT1)
        put(PC, rr, 6, "=" + f_rp(f"B{rr}", NAMES)[1:-1], None, PCT2)
        put(PC, rr, 7, f"=s_cod*C{rr}", None, "0.0")
        put(PC, rr, 8, f"=G{rr}*lam*(E{rr}-c_conv*rho*F{rr})", None, "0.00")
        put(PC, rr, 9, f"=G{rr}*D{rr}*((1-E{rr})-c_conv*(1-rho*F{rr}))", None, RS)
        put(PC, rr, 10, f"=G{rr}*((1+lam)*(E{rr}-c_conv*rho*F{rr})-(1-c_conv)+c_conv*dlt*(1-rho*F{rr}))", None, "0.00")
        put(PC, rr, 11, f"=(1-c_conv)*G{rr}*D{rr}", None, RS)
        for j, src in enumerate("GHIJK"):
            fmt = RS if src in "IK" else "0.0"
            put(PC, rr, 12 + j, f"=SUM(${src}${first}:{src}{rr})*1000/norm_orders", None, fmt)
    PC.freeze_panes = PC.cell(row=first, column=2)
    ch = ScatterChart()
    ch.title = "Cumulative net change vs COD orders switched (per 1,000 orders)"
    ch.x_axis.title, ch.y_axis.title = "COD orders switched per 1,000", "Net change in contribution (m)"
    ser = Series(Reference(PC, min_col=15, min_row=first, max_row=last),
                 Reference(PC, min_col=12, min_row=first, max_row=last), title="At the Inputs values")
    ser.marker.symbol = "none"
    ser.graphicalProperties.line.solidFill = "1F4E79"
    ch.series.append(ser)
    ch.varyColors = False
    ch.x_axis.tickLblPos = "low"
    ch.x_axis.number_format = ch.y_axis.number_format = "0"
    ch.roundedCorners = False
    ch.legend = None
    for t in (ch.title, ch.x_axis.title, ch.y_axis.title):
        t.overlay = False
    ch.x_axis.delete = ch.y_axis.delete = False
    ch.height, ch.width = 9, 18
    arial(ch)
    PC.add_chart(ch, "R4")

    # ---------- Tornado ----------
    widths(TO, [70, 12, 12, 16, 16, 16, 16])
    put(TO, 1, 1, "Tornado: prepaid-only in the top-risk band (section 7)", "title")
    note(TO, 2, "Net change in contribution per 1,000 band orders (units of m) if COD is switched to prepaid-only, "
                "moving one input at a time across its range. The band rate is May's, out of sample, and conditional "
                "on passing: optimistic when the pass is marginal (band rate and net change biased upward, "
                "break-even c biased downward). The lower-bound version uses the lift's 2.5th percentile.", 7)
    put(TO, 4, 1, "Band RTO rate used (section 5 passed: top-risk band; else all orders)")
    put(TO, 4, 2, "=IF(s5_passed=1,r_band,may_rate)", None, PCT2)
    name(wb, "r_tor", TO, 4, 2)
    put(TO, 5, 1, "Net change per 1,000 band orders at the Inputs values (m)")
    put(TO, 5, 2, "=1000*s_cod*" + f_net("r_tor", NAMES), None, "0.0")
    name(wb, "tor_base", TO, 5, 2)
    put(TO, 6, 1, "Band break-even c (point): prepaid-only pays above this")
    put(TO, 6, 2, "=" + f_cstar("r_band", NAMES), None, R3)
    put(TO, 7, 1, "Band break-even c (lower-bound version)")
    put(TO, 7, 2, "=" + f_cstar("r_lb", NAMES), None, R3)
    put(TO, 8, 1, "Net change per 1,000 band orders, lower-bound version (m)")
    put(TO, 8, 2, "=1000*s_cod*" + f_net("r_lb", NAMES), None, "0.0")
    heads(TO, 10, 1, ["Input", "Low", "High", "Net at low (m)", "Net at high (m)", "Low − base", "High − base"])
    for i, key in enumerate(RANGES):
        rr = 11 + i
        lo, hi = f"'Inputs'!$C${pos[key]}", f"'Inputs'!$D${pos[key]}"
        put(TO, rr, 1, LABEL[key])
        put(TO, rr, 2, f"={lo}", None, R3)
        put(TO, rr, 3, f"={hi}", None, R3)
        for j, ref in enumerate((lo, hi)):
            p = P(**{key: ref})
            put(TO, rr, 4 + j, f"=1000*{p['s']}*" + f_net("r_tor", p), None, "0.0")
        put(TO, rr, 6, f"=D{rr}-tor_base", None, "0.0")
        put(TO, rr, 7, f"=E{rr}-tor_base", None, "0.0")
    bc = BarChart()
    bc.type, bc.grouping, bc.overlap = "bar", "clustered", 0
    bc.title = "Net change per 1,000 band orders at each range end (m)"
    bc.add_data(Reference(TO, min_col=4, max_col=5, min_row=10, max_row=16), titles_from_data=True)
    bc.set_categories(Reference(TO, min_col=1, min_row=11, max_row=16))
    bc.roundedCorners = False
    bc.varyColors = False
    for sr, col in zip(bc.series, ("4472C4", "ED7D31")):
        sr.invertIfNegative = False  # else Excel draws every negative bar hollow
        sr.graphicalProperties.solidFill = col
    bc.x_axis.title, bc.y_axis.title = "Input", "Net change per 1,000 band orders (m); 0 = break-even"
    bc.x_axis.title.overlay = bc.y_axis.title.overlay = False
    bc.x_axis.tickLblPos = "low"
    bc.y_axis.number_format = "0"
    bc.legend.overlay = False
    bc.title.overlay = False
    bc.x_axis.delete = bc.y_axis.delete = False
    bc.height, bc.width = 9, 18
    arial(bc)
    TO.add_chart(bc, "A19")

    # ---------- Fee & discount ----------
    widths(FD, [98, 14, 14, 14, 50])
    put(FD, 1, 1, "COD fee and prepaid discount break-evens (section 7)", "title")
    note(FD, 2, "At the band RTO rate (May, out of sample; conditional on passing, so optimistic when the pass is "
                "marginal). f and d are in units of m. a* ignores switches to prepaid (the test measures "
                "them); g* assumes buyers who switch for a discount have prepaid RTO r_p (ρ applies only to forced "
                "switchers).", 5)
    put(FD, 4, 1, "RTO rate used (band)")
    put(FD, 4, 2, "=r_tor", None, PCT2)
    put(FD, 5, 1, "r_c")
    put(FD, 5, 2, "=" + f_rc("r_tor", NAMES), None, PCT2)
    name(wb, "fd_rc", FD, 5, 2)
    put(FD, 6, 1, "r_p")
    put(FD, 6, 2, "=" + f_rp("r_tor", NAMES)[1:-1], None, PCT2)
    name(wb, "fd_rp", FD, 6, 2)

    def a_star(f):
        den = f"((1+{f})*(1-fd_rc)-lam*fd_rc)"
        return f'=IF({den}<=0,1,MIN(1,{f}*(1-fd_rc)/{den}))'

    def g_star(d):
        den = f"(s_cod*((1+dlt-{d})*(1-fd_rp)-lam*fd_rp-1+fd_rc*(1+lam)))"
        return (f'=IF({den}<=0,"the discount never pays",IF((1-s_cod)*{d}*(1-fd_rp)/{den}>1,'
                f'"the discount never pays",(1-s_cod)*{d}*(1-fd_rp)/{den}))')

    put(FD, 8, 1, "At the Inputs fee f: largest share of COD buyers who can abandon before the fee loses money (a*)")
    put(FD, 8, 2, a_star("fee_f"), None, PCT1)
    put(FD, 8, 5, "1 (100%) means the fee pays at any abandonment", "note")
    put(FD, 9, 1, "At the Inputs discount d: share of COD buyers who must switch to prepaid (g*)")
    put(FD, 9, 2, g_star("disc_d"), None, PCT1)
    heads(FD, 11, 1, ["Illustrative grid (units of m)", "", "", ""])
    put(FD, 12, 1, "a* for a COD fee of …")
    put(FD, 13, 1, "g* for a prepaid discount of …")
    for j, v in enumerate((0.05, 0.10, 0.20)):
        col = get_column_letter(2 + j)
        put(FD, 11, 2 + j, v, "head", "0.00")
        put(FD, 12, 2 + j, a_star(f"{col}$11"), None, PCT1)
        put(FD, 13, 2 + j, g_star(f"{col}$11"), None, PCT1)

    # ---------- Test size ----------
    widths(TS, [62, 16, 70])
    put(TS, 1, 1, "Test size (section 8, branch " + PW["branch"] + ")", "title")
    note(TS, 2, "Customers per arm to detect a shift Δc in c, prepaid-only vs control, per randomised customer "
                "(intention to treat). Only a party that controls checkout (a platform, or a seller on its own D2C "
                "site) can run this test. Days use this seller's April–May 2022 orders in the test population (the "
                "band's districts; daily orders in C14), not its total volume, only to show the scale. The branch "
                "is provisional on a pre-launch re-run of section 5 and on legal sign-off.", 3)
    ts = [("ts_rc", "r_c in the test population", "=" + f_rc("pow_r", NAMES), PCT2),
          ("ts_rp", "r_p in the test population", "=" + f_rp("pow_r", NAMES)[1:-1], PCT2),
          ("ts_m0", "Control: mean contribution per customer (m)",
           "=p_conv*(s_cod*((1-ts_rc)-lam*ts_rc)+(1-s_cod)*((1+dlt)*(1-ts_rp)-lam*ts_rp))", R4),
          ("ts_v0", "Control: variance",
           "=p_conv*(s_cod*((1-ts_rc)+lam^2*ts_rc)+(1-s_cod)*((1+dlt)^2*(1-ts_rp)+lam^2*ts_rp))-ts_m0^2", R4),
          ("ts_m1", "Prepaid-only: mean contribution per customer (m)",
           "=p_conv*((1-s_cod)*((1+dlt)*(1-ts_rp)-lam*ts_rp)+s_cod*c_conv*((1+dlt)*(1-rho*ts_rp)-lam*rho*ts_rp))", R4),
          ("ts_v1", "Prepaid-only: variance",
           "=p_conv*((1-s_cod)*((1+dlt)^2*(1-ts_rp)+lam^2*ts_rp)+s_cod*c_conv*((1+dlt)^2*(1-rho*ts_rp)"
           "+lam^2*rho*ts_rp))-ts_m1^2", R4),
          ("ts_z", "z(1 − α/2) + z(0.80)", "=NORMSINV(1-pow_alpha/2)+NORMSINV(0.8)", R4),
          ("ts_dmin", "δ_min = p·s·Δc·[(1 + δ)(1 − ρ·r_p) − λ·ρ·r_p]",
           "=p_conv*s_cod*delta_c*((1+dlt)*(1-rho*ts_rp)-lam*rho*ts_rp)", R4),
          ("ts_n", "Customers per arm (unrounded)", '=IF(ts_dmin<=0,"undefined: Δc changes nothing at these inputs",ts_z^2*(ts_v0+ts_v1)/ts_dmin^2)', "0.0"),
          (None, "Customers per arm", "=IF(ISNUMBER(ts_n),ROUNDUP(ts_n,0),ts_n)", INT),
          ("ts_days", "Days at this seller's 2022 test-population volume (arms × n ÷ daily orders in the band's "
                      "districts, scaled by p)",
           "=IF(ISNUMBER(ts_n),pow_arms*ts_n/(pow_daily/p_conv),ts_n)", "0.0"),
          (None, "Over 90 days (impractical for one seller)?", '=IF(ISNUMBER(ts_days),IF(ts_days>90,"yes","no"),ts_days)', None),
          (None, "Pincode-cluster randomisation: multiplier (lower bound)", "=1+(m_p-1)/(kappa_fit+1)", R3),
          (None, "Pincode-cluster randomisation: customers per arm (lower bound)",
           "=IF(ISNUMBER(ts_n),ROUNDUP(ROUNDUP(ts_n,0)*(1+(m_p-1)/(kappa_fit+1)),0),ts_n)", INT)]
    for i, (nm, label, f, fmt) in enumerate(ts):
        put(TS, 4 + i, 1, label).alignment = Alignment(wrap_text=True, vertical="top")
        TS.row_dimensions[4 + i].height = 13 * math.ceil(len(label) / 62) + 2
        put(TS, 4 + i, 2, f, None, fmt)
        if nm:
            name(wb, nm, TS, 4 + i, 2)
    put(TS, 14, 3, '="at "&TEXT(pow_daily,"0.0")&" resolved orders a day in the test population (From script)"')
    heads(TS, 20, 1, ["Δc (pre-registered grid; at the Inputs values, including p)", "Customers per arm", "Days"])
    for j, v in enumerate((0.05, 0.10, 0.20)):
        rr = 21 + j
        dmin = f"(p_conv*s_cod*$A{rr}*((1+dlt)*(1-rho*ts_rp)-lam*rho*ts_rp))"
        put(TS, rr, 1, v, "pasted", R3)
        put(TS, rr, 2, f'=IF({dmin}<=0,"undefined",ROUNDUP(ts_z^2*(ts_v0+ts_v1)/{dmin}^2,0))', None, INT)
        put(TS, rr, 3, f'=IF({dmin}<=0,"undefined",pow_arms*(ts_z^2*(ts_v0+ts_v1)/{dmin}^2)/(pow_daily/p_conv))', None, "0.0")

    # ---------- About ----------
    widths(AB, [110])
    put(AB, 1, 1, "COD/RTO break-even calculator", "title")
    lines = [
        ("What it does", "bold"),
        ("Recomputes the COD break-even, district labels, policy curve, tornado, fee and discount break-evens and test "
         "size from pasted analysis results, when you edit the yellow cells on the Inputs sheet.", None),
        ("Headline (pre-registered, at the base inputs)", "bold"),
        (headline(), None),
        ("Legend", "bold"),
        ("Blue on yellow: inputs you may edit. Blue on grey: values pasted from the analysis (results.json and "
         "out/*.csv; do not edit). Black: formulas. Green: links. Orange-filled rows on Districts: live candidate or "
         "watch districts.", None),
        ("Read with care", "bold"),
        ("Contribution figures are in units of m (one delivered COD order's contribution) at assumed s, k, c, λ, δ, ρ; "
         "this workbook states no ₹ or annualised saving. Three inputs have no source. The data is one Indian apparel "
         "seller's Easy Ship orders on Amazon.in, April–May 2022, with no payment mode: the COD economics are "
         "modelled, not observed. Live district P and labels use the point fit; the pre-registered labels average "
         f"1,000 bootstrap fits. {gap_txt} If this workbook and the scripts disagree, the scripts win.", None),
        ("Sources", "bold"),
        ("ANALYSIS_PLAN.md (locked c328425, amended 5fad8e6); analysis commit 319a03b; results.json. Built by "
         f"04_calculator.py. At the base inputs, '--check' compares {CHECKED}.", None)]
    for i, (text, kind) in enumerate(lines):
        c = put(AB, 3 + i, 1, text, kind)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if kind is None:
            AB.row_dimensions[3 + i].height = 13 * math.ceil(len(text) / 120) + 3

    for ws in wb.worksheets:
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = (2 if ws is PC else 1), 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
    wb.save(XLSX)
    print(f"Wrote {XLSX.name}")


def check():
    """Compare Excel's recalculated values at the base inputs with results.json and Python (see CHECKED).
    Needs only the committed results.json and workbook; out/ adds the posterior-mean comparison."""
    wb = load_workbook(XLSX, data_only=True)
    bad = []

    def eq(label, got, want, tol=1e-6):
        if isinstance(want, float) and math.isinf(want):
            want = 1.0  # the sheet stores "never pays" as 1
        try:
            ok = got == want if isinstance(want, str) else abs(float(got) - want) <= tol * max(1, abs(want))
        except (TypeError, ValueError):  # blank or text where a number is expected
            ok = False
        if not ok:
            bad.append(f"{label}: workbook {got!r} vs results {want!r}")
        return ok

    def val(sheet, addr):
        return wb[sheet][addr].value

    errs = [f"{ws.title}!{c.coordinate}={c.value}" for ws in wb for row in ws.iter_rows() for c in row
            if isinstance(c.value, str) and c.value.startswith("#")]
    bad += [f"Excel error {e}" for e in errs]
    th = S7["thresholds"]
    eq("D", val("Threshold", "B3"), th["D"])
    eq("r_d*", val("Threshold", "B5"), th["r_d_star"])
    eq("r_c at threshold", val("Threshold", "B6"), th["r_c_at_threshold"])
    eq("r_p at threshold", val("Threshold", "B7"), th["r_p_at_threshold"])
    eq("constant-prepaid threshold", val("Threshold", "B9"), th["constant_prepaid_threshold"])
    for i, (k, v) in enumerate(th["r_d_star_range_ends"].items()):
        eq(f"r_d* {k}", val("Threshold", f"B{14 + i}"), v)
    t = S7["tornado"]
    eq("tornado base", val("Tornado", "B5"), t["base_net_per_1000"])
    eq("band c* point", val("Tornado", "B6"), t["band"]["point"]["break_even_c"])
    eq("band c* lower bound", val("Tornado", "B7"), t["band"]["lower_bound_version"]["break_even_c"])
    eq("band net lower bound", val("Tornado", "B8"), t["band"]["lower_bound_version"]["net_per_1000"])
    for i, key in enumerate(RANGES):
        eq(f"tornado {key}_low", val("Tornado", f"D{11 + i}"), t["swings"][f"{key}_low"])
        eq(f"tornado {key}_high", val("Tornado", f"E{11 + i}"), t["swings"][f"{key}_high"])
    fd = S7["fee_discount_break_evens"]
    for j, v in enumerate(("0.05", "0.1", "0.2")):
        eq(f"a* {v}", val("Fee & discount", f"{'BCD'[j]}12"), fd["a_star"][v])
        eq(f"g* {v}", val("Fee & discount", f"{'BCD'[j]}13"), fd["g_star"][v])
    for j, v in enumerate(("0.05", "0.1", "0.2")):
        eq(f"power n {v}", val("Test size", f"B{21 + j}"), PW["by_delta_c"][v]["n_per_arm"])
        eq(f"power days {v}", val("Test size", f"C{21 + j}"), PW["by_delta_c"][v]["days"])
    eq("variance, control", val("Test size", "B7"), PW["var_control"])
    eq("variance, prepaid-only", val("Test size", "B9"), PW["var_prepaid_only"])
    eq("delta_min main", val("Test size", "B11"), PW["by_delta_c"]["0.1"]["delta_min"])
    eq("power n main", val("Test size", "B13"), PW["by_delta_c"]["0.1"]["n_per_arm"])
    eq("power days main", val("Test size", "B14"), PW["main_days"])
    eq("over 90 days", val("Test size", "B15"), "yes" if PW["impractical_over_90_days"] else "no")
    eq("pincode multiplier", val("Test size", "B16"), PW["pincode_cluster_multiplier_lower_bound"])
    eq("pincode n", val("Test size", "B17"), PW["n_per_arm_pincode_cluster_lower_bound"])
    ref = S7["policy_curve"]["curves"]["base"]
    pc = wb["Policy curve"]
    n = len(ref["cell"])
    for col, key in zip("LMNOP", ["cod_switched", "rto_cost_avoided_m", "delivered_gmv_lost_rs", "net_change_m",
                                  "placed_gmv_lost_rs"]):
        got = np.array([pc[f"{col}{5 + i}"].value for i in range(n)], float)
        if not np.allclose(got, ref[key], atol=6e-5, rtol=0):
            bad.append(f"policy curve {key}: max diff {np.max(np.abs(got - np.array(ref[key]))):.2e}")
    di = wb["Districts"]
    rows = range(7, 7 + S6["named_districts"])
    col = lambda c: np.array([di[f"{c}{r}"].value for r in rows], float)  # noqa: E731
    want_p = point_P(col("D"), col("C"), col("F"), th["r_d_star"])  # y, n, mu_g as pasted
    for r, w in zip(rows, want_p):
        eq(f"live P Districts!M{r}", di[f"M{r}"].value, float(w))
    lab = labels(want_p)
    eq("live candidates", di["C3"].value, int((lab == "candidate").sum()))
    eq("live watch", di["D3"].value, int((lab == "watch").sum()))
    msg = f"Live P (point fit): max {np.max(want_p):.4f}"
    if (OUT / "named_districts.csv").exists():
        named = pd.read_csv(OUT / "named_districts.csv")
        post = dict(zip(zip(named["state"], named["district"]), named["post_mean"]))
        for r in rows:
            eq(f"posterior mean Districts!G{r}", di[f"G{r}"].value, post.get((di[f"A{r}"].value, di[f"B{r}"].value)))
        msg += f"; pre-registered P max {named['P'].max():.4f}"
    else:
        msg += "; out/named_districts.csv not found, so posterior means were not compared"
    print(msg)
    if bad:
        print("MISMATCHES:\n  " + "\n  ".join(bad))
        sys.exit(1)
    print(f"All checks passed at the base inputs ({len(errs)} Excel errors). Compared: {CHECKED}.")


if __name__ == "__main__":
    check() if "--check" in sys.argv else build()
