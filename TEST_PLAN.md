# Test plan: COD fee, prepaid discount and prepaid-only in the top-risk band

**Status:** this document turns section 8 of [ANALYSIS_PLAN.md](https://github.com/Paarth01/cod-rto-policy/blob/main/ANALYSIS_PLAN.md) into a launch checklist. It adds no new decisions; if the two ever disagree, the plan wins.
- **The plan's commits:** locked `c328425`, amended `5fad8e6`, and again in `319a03b`.
- **Fields to fill:** every field marked **[set before launch]** is filled in and committed before the first customer is randomised. After that it is never changed.
- **Where the 2022 numbers come from:** [results.json](results.json). They size the test; they do not choose its population.
- **Section numbers:** a bare "section N" is this document; the plan's sections are always written "plan section N".

## 1. Purpose and owner
- **Owner:** the payments or checkout PM at a platform that controls COD eligibility, or a seller running its own D2C checkout. Only the party that controls checkout can randomise payment options. Amazon-labelled seller-forum replies, which are not official policy and are unverified, say an Amazon Easy Ship seller cannot switch COD off.
- **The question:** when COD is removed, what share of COD buyers complete a prepaid checkout (**c**)? And does a COD fee, a prepaid discount or prepaid-only beat keeping COD on contribution?
- **Why now:** in the 2022 data, April district risk ranked May orders better than chance (lift 1.42, 95% interval 1.21–1.66). In the top-risk band, prepaid-only pays only if c is at least 0.78 at the base inputs, or 0.81 at the lift's 2.5th percentile. The 0.78 is conditional on passing and optimistic when the pass is marginal. No district was a candidate for restriction. c is the input nobody has measured.

## 2. Before launch

| # | Step | Owner | Done |
|---|---|---|---|
| 1 | **Re-run plan section 5** on the latest 3 complete months: fit on the first two, score the third. It passes only if the 2.5th percentile of the 10,000 bootstrap lifts is above 1 **and** G_band ≥ 10. A fail or an inconclusive result means branch A (section 3). The scripts are tied to the 2022 files; adapt them as listed below, not the method, and commit the adapted copy before running it. | Analyst | ☐ |
| 2 | **Define the branch B population** (rules below). | Analyst | ☐ |
| 3 | **Fix the inputs** and record them below: λ and δ from finance's ₹ values; the fee f and discount d; guardrail tolerances; the randomisation unit. | Finance, payments | ☐ |
| 4 | **Get legal sign-off** for the fee arm (the fee must be shown with the item price before the payment step) and for randomised discounts. Apply the fallbacks in section 3. The plan has none for a cleared fee with an uncleared discount; see section 3. | Legal | ☐ |
| 5 | **Size the test** at the platform's own volume and payment-step conversion p, using the formula in section 6. The calculator's Test size sheet only shows the 2022 scale: it sizes branch B with r, daily orders, arms and α pasted from `results.json` (grey cells, not inputs), so it cannot size the platform's test or branch A. | Analyst | ☐ |
| 6 | **Commit** this file with every field filled, and commit the test's analysis script, before the first customer is randomised. | Analyst | ☐ |

**Adapting the scripts, step 1:** the 2022 files are fixed by the hashes in `results.json`, so make these changes in the adapted copy only.
- **Inputs:**
  - input hashes in `01_build.py` and `common.py`;
  - the input file names (`archive.zip`, `Amazon Sale Report.csv`, `pincode.csv`) in both `01_build.py` and `common.check_hashes()`;
  - column names and date format in `01_build.py`;
  - status strings and window dates in `sql/01_clean.sql`;
  - `DAYS = 62` in `03_policy.py`.
- **A window start:** `sql/01_clean.sql` has only upper date cut-offs, because the 2022 file starts on 31 Mar 2022. Add a start-date bound to both `in_window` and the `period` CASE. Without it, every order dated before the window falls into the fit months and the section-6 fit.
- **Guards to add before running.** The 2022 code lacks them; none would have changed a 2022 result.
  - **Empty state group:** stop with an error if any of the 19 state groups has no district in a fit (section 5's first two months, or section 6's three). The 2022 code leaves that group's μ_g at its start value of 0.5, with no warning. It then uses that value as the score for the group's no-district cell and for its districts with no orders in the fit months, and as the rate of its no-district orders in the policy curve. The plan has no rule for this case, so one must be set by a dated entry in the plan's change log before going on.
  - **Factor tests in `02_rto.py`:** write the section-5 result before the section-6 factor tests run, so a failure there cannot block it. Tied value-quartile cut points make `pd.cut` fail: use the unique cut points, label the bins that remain, use those labels in the factor test and the descriptive model, and report the number of bins. A level with no orders makes the score test fail on a singular matrix: drop it and report it, and if fewer than 2 levels remain, skip that factor (no p-value, left out of the Benjamini-Hochberg adjustment). The secondary factors do not decide the branch.
  - **Build fingerprint:** have `01_build.py` write its own SHA-256 and that of `sql/01_clean.sql` into `cod_rto.db`, and have the analysis scripts compare them with the current files before reading the database. The 2022 code hashes those two files only when results are written, so a database built by older code would pass.
  - **Synthetic switch:** stop unless `COD_SYNTHETIC` is unset or a non-empty integer seed. The 2022 code treats an empty value as a real run.
- **Nothing else:** adapt only these, not the method.

**The branch B population, step 2:**
- **Who is in it:** customers reaching the payment step with a delivery pincode in either:
  - the re-run's top-risk band districts (crossing-block districts in full), or
  - any candidate or watch district from the plan section-6 fit on all 3 months.
- **The 20% fill:** no-district and UNKNOWN cells take part in it, then are dropped from the population.
- **Pincodes:** they map to districts by rule 3 of the plan.

**Fixed before launch** (none of these may change after the first customer is randomised):

| Field | Value |
|---|---|
| λ = L ÷ m (L = forward + reverse shipping + handling per RTO; m = contribution of a delivered COD order, net of forward shipping, COD collection cost and expected post-delivery returns, at the mean order value) | **[set before launch]** |
| δ = (COD collection cost − prepaid gateway fee per delivered order) ÷ m | **[set before launch]** |
| COD fee f (₹ and in units of m) | **[set before launch]** |
| Prepaid discount d (₹ and in units of m) | **[set before launch]** |
| Randomisation unit: customer (default) or pincode cluster | **[set before launch]** |
| Tolerance: orders placed in the 60 days after the window (largest allowed fall against control) | **[set before launch]** |
| Tolerance: customer contacts (largest allowed rise against control) | **[set before launch]** |
| Tolerance: cancellations (largest allowed rise against control) | **[set before launch]** |
| Tolerance: post-delivery customer returns (largest allowed rise against control) | **[set before launch]** |
| Plan section-5 re-run (step 1): months used, lift, 95% interval, G_band, pass or fail, and so the branch | **[set before launch]** |
| Legal sign-off (step 4): arms cleared, α per comparison and interval level (98.3%, 97.5% or 95%) | **[set before launch]** |
| Population (step 2): the (state, district) list, and the pincode directory file used (SHA-256) | **[set before launch]** |
| Payment-step conversion p used for sizing | **[set before launch]** |
| Customers per arm n (step 5) | **[set before launch]** |

## 3. Design
- **Branch B** applies if the plan section-5 re-run passes.
  - **Arms:** control (COD as now), COD fee, prepaid discount, prepaid-only.
  - **Comparisons:** each arm against control, with Holm correction across the 3, two-sided α = 0.05. Intervals are reported at the Bonferroni level (98.3%).
- **Branch A** applies if the re-run fails or is inconclusive.
  - **Population:** all customers reaching the payment step with an Easy Ship COD-eligible order.
  - **Arms:** control against a COD fee; one comparison, two-sided α = 0.05.
- **Legal fallbacks:**
  - If the fee is not cleared, A tests the prepaid discount instead, and B drops the fee arm. That gives Holm over 2 comparisons, α = 0.05/2 in sizing, and 97.5% wherever 98.3% appears in this document.
  - If neither the fee nor the discount is cleared, A is not run, and B compares prepaid-only with control alone (α = 0.05, 95% intervals).
  - If the fee is cleared but randomised discounts are not, the plan sets no rule. A runs as planned. B's arms, α and interval level must be fixed by a dated entry in the plan's change log before launch; this document cannot decide them.
- **Unit:**
  - By default the customer is the unit, randomised on first reaching the payment step and stratified by district.
  - Pincode-cluster randomisation is the alternative if couriers or word of mouth could spill over between arms.
  - The unit is fixed in step 3 and never changed.
- **Timing:**
  - Each customer is followed for 14 days after first reaching the payment step.
  - Outcomes are read 45 days after the last customer's window closes.
  - The adoption decision waits until the 60-day guardrail window has also closed.

## 4. Metrics
**Primary: contribution per randomised customer**, in units of m, by intention to treat. It is summed over the orders the customer places in the 14-day window:

| Event | Value |
|---|---|
| Delivered COD order | 1, or 1 + f in the fee arm |
| Delivered prepaid order | 1 + δ, or 1 + δ − d in the discount arm. The discount applies to every prepaid order in that arm, including buyers who would have prepaid anyway. |
| RTO (any arm) | −λ. The fee is not collected on an RTO, and a refunded prepaid order earns nothing. |
| Order cancelled before shipping | 0 |
| Lost, damaged or still unresolved at the read date | −λ |
| Customer who places no order | 0 |

Counts of every event type are reported by arm, so contribution can be recomputed at any λ.

**Secondary** (all intervals at 98.3%):
- **c** = 1 − (P_C − P_PO) ÷ C_C.
  - P is placed orders per customer; C_C is COD orders per customer in control.
  - It assumes buyers who already prepay are unaffected.
  - The interval comes from the delta method, truncated to [0, 1].
- **k̂** = control's COD RTOs per resolved COD order ÷ control's prepaid RTOs per resolved prepaid order. The interval is the delta method on log k̂, exponentiated.
- **ρ̂** = (R_PO − R_C) ÷ [(P_PO − Pre_C) · r̂_p,C].
  - R is prepaid RTOs per customer; Pre_C is control's prepaid orders per customer; r̂_p,C is control's prepaid RTO rate.
  - The interval is the delta method on log ρ̂, undefined if ρ̂ ≤ 0.
  - The plain ratio of prepaid RTO rates between the two arms is reported as a test of ρ = 1 only.
- **s:** the control arm's COD share of resolved orders (delivered or RTO), as plan section 7 defines s. Rule 5 uses it.

**Guardrails**, per randomised customer, with tolerances fixed in section 2:
- orders placed in the 60 days after the window;
- customer contacts;
- cancellations;
- post-delivery customer returns.

**Diagnostic, not a guardrail:** placed-order conversion. In the prepaid-only arm it falls by about (1 − c)·s by design. It blocks no arm.

## 5. Decision rules
1. **Test.** Each comparison is a two-sided Welch t-test of the difference in mean contribution per customer, with no covariates. Under pincode-cluster randomisation, the same difference is tested with pincode-cluster-robust standard errors. Holm is applied to these p-values, and the intervals use the same SEs.
2. **Adopt an arm** only if its contribution minus control's is positive and significant after Holm, **and** its point estimate on every guardrail is within tolerance.
3. **If several arms qualify,** adopt the highest point estimate. Ties within 0.01 m go to the least restrictive arm: fee, then discount, then prepaid-only.
4. **Prepaid-only needs a significant result, the top spot and a restrict district.** It is applied only when it is the highest qualifying arm (rules 2–3), and then only in districts inside the population labelled **restrict** by rule 5. If it is significant but no district is restrict, or a district is restrict but the arm is not significant, no district is restricted. When it is the highest qualifying arm, every other district in the population (all of them if none is restrict) gets whichever of the fee and discount arms qualifies with the higher estimate (rule 3's tie rule), or control if neither does.
5. **The restrict label** (plan section 7, after the test):
   - **Inputs:**
     - s = control's measured COD share of resolved orders;
     - λ and δ are the fixed values from section 2;
     - c, k and ρ come from their 98.3% intervals.
   - **Fallback:** if control has fewer than 20 prepaid RTOs, k = 7.1 and ρ = 3 (their conservative range ends), and the test's k̂ and ρ̂ are reported descriptively only.
   - **Threshold:** at each corner, r_d\* = D·[1 − c·(1 + δ)] ÷ Q, with D = s·k + 1 − s and Q as defined below. It is 0 if c·(1 + δ) ≥ 1, and the Q ≤ 0 rule takes precedence (plan section 7). r_d\* is the largest value over the corners of the intervals of c, k and ρ, using the fixed values above where they apply.
   - **Never pays:** if, at any corner, Q = (1 + λ)·k − c·ρ·(1 + δ + λ) ≤ 0, prepaid-only never pays and no district is restricted. The same holds if k̂ or ρ̂ is undefined or ≤ 0, wherever the test's own k and ρ are used.
   - **The label:** P_d = P(district RTO rate > r_d\*) is computed with district posteriors re-estimated by the plan section-6 code on the same 3 months. A district inside the population with P_d ≥ 0.9 is **restrict**.

## 6. Sample size
Customers per arm, for prepaid-only against control, by intention to treat:

**n = (z₁₋α/₂ + z₀.₈₀)² · (σ₀² + σ₁²) ÷ δ_min²**, with δ_min = p·s·Δc·[(1 + δ)(1 − ρ·r_p) − λ·ρ·r_p]

- **α:** 0.05/3 in branch B and 0.05 in branch A, changed by the legal fallbacks in section 3. Δc = 0.10 is the main size; 0.05 and 0.20 are also reported.
- **Inputs:** the plan's base case (s 0.72, k 8.2, c 0.5, λ 1, δ 0, ρ 1). r is the resolved-order RTO rate in the scored month (May, in 2022) over the population's districts in B, or over all Easy Ship orders in A.
- **The two variances:** σ₀² and σ₁² come from the control and prepaid-only mixtures in plan section 8, at r, with r_p = r ÷ (s·k + 1 − s) and r_c = k·r_p.
- **Days** = arms × n ÷ (daily resolved orders in the population ÷ p), assuming one order per customer.
- **Pincode clusters:** m_p is the order-weighted mean orders per pincode in the population, and κ̂ is the plan section-6 beta-binomial concentration.
- **Branch A** uses δ_min = 0.05·p m and control's variance for both arms.

**At the 2022 numbers, for scale only:**
- **Population:** 4,608 resolved April–May Easy Ship orders in the 2022 band's districts, crossing block in full (there was no candidate or watch district). That is about 74 a day over 62 days, with a May RTO rate of 9.2%. The band itself, with its fractional crossing block and no-district cells, is 9.3%.
- **Settings:** base inputs, α = 0.05/3, 4 arms, p = 1.
- **Result:**

| Shift in c to detect | Customers per arm | Days at 74 orders a day |
|---:|---:|---:|
| 0.05 | 5,066 | 273 |
| 0.10 | 1,267 | 68 |
| 0.20 | 317 | 17 |

- **Lower bounds:** p = 1 gives the lower bound on n and days. Pincode-cluster randomisation multiplies n by at least 1 + (m_p − 1) ÷ (κ̂ + 1), giving at least 1,336 per arm here.
- **Cost:** at the base inputs, the prepaid-only arm forgoes about 0.19 m per customer against control. That is about 246 m over 1,267 customers, the price of measuring c.
- **What this size can and cannot show:** it measures c, but restrict is unlikely. Control would see only about 5 prepaid RTOs, fewer than the 20 rule 5 needs, so k and ρ fall back to their conservative ends (7.1 and 3). **Restricting a district needs a larger test.**
- **The 90-day rule:** it applies to the main size (Δc = 0.10) at p = 1. At the 2022 numbers that is 68 days, under 90, so the rule does not trigger (`results.json`: `impractical_over_90_days` is false). If the main size needs more than 90 days at p = 1, the test needs a platform's volume. The 68 days is a lower bound: with the same inputs at p = 0.5 it is about 129 days.

## 7. Risks and what this test does not measure
- **Lost lifetime value:** only up to 60 days after the window, through the repeat-order guardrail.
- **Spillover:** customers in one district can talk, and couriers serve whole areas. Use pincode clusters if this is likely.
- **Season and mix:** a 14-day window in one season may not hold in another. The re-run's 3 months fix the population, not the season of the test.
- **Fairness:** any rule by place falls on every buyer there who cannot prepay. Finer levers are untested here: buyer history, address checks, COD order confirmation, partial advance payment.
- **Regulation:** in October 2025 the Consumer Affairs Minister announced an investigation into extra COD charges as a dark pattern; the outcome is unknown here. The CCPA's 2023 guidelines list drip pricing.
