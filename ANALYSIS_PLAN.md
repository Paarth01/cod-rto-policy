# Analysis plan: which COD orders cost more than they earn?

**Status: draft, not yet committed.** Drafted 30 Dec 2026. Revised the same day after a blind review in four parts (statistics, data and measurement, payments economics, consistency). An adversarial verifier checked each of the 53 findings: 52 were confirmed and are addressed below, and 1 was refuted. A second blind re-check of the rewrite found 18 more issues, all fixed. The plan is locked by its git commit, which must come before any RTO rate is compared between places, products or months. Any change made after results are seen goes in the change log at the bottom, with the reason.

**What was seen before this plan was locked:**
- From `00_status_check.py`:
  - the overall distribution of `Status`, `Courier Status` and `Fulfilment`, and the Status × Fulfilment table;
  - the share of merchant rows not yet final, by order month;
  - postal-code coverage and the pincode-directory join rate.
  - The not-final share counts "Returning to Seller" (an RTO status under section 3) as not final, so it mixes RTOs in transit with pending orders. It is 0.000 and 0.001 for April and May.
- From `00b_volumes.py`:
  - line counts per order and the check that no order's lines carry two statuses;
  - **resolved-order counts** (delivered and RTO together, never split) by month, district and state.
- The reviewers inspected the same volumes, order values by district, and non-outcome fields such as promotion IDs, quantities and state spellings.

The overall status counts imply that about 7% of resolved merchant shipments end in RTO. **No one has computed an RTO rate or RTO count by state, district, category, order value, B2B flag or month.**

## Plan on one page
- **Decision:** a payments or checkout team can keep cash on delivery (COD), add a COD fee, offer a prepaid discount, or allow prepaid only. Where, if anywhere, does COD cost more than it earns, and how should that be tested?
- **Evidence:** one Indian apparel seller's Amazon.in orders, April–May 2022. Only its merchant-fulfilled (Easy Ship) orders record a delivery outcome, so only those are used. The analysis measures RTO (return to origin: the parcel comes back undelivered) by place.
- **What the data cannot show:** it has **no payment mode**. The COD share, the COD-to-prepaid RTO ratio, the cost of an RTO, and above all the share of COD buyers who would pay upfront (c) are inputs with published ranges or none at all. They are never findings.
- **Main tests:**
  - Is geography a stable signal? District risk estimated on April orders must rank May orders: the top-risk 20% of May orders must have a reliably higher RTO rate than average (section 5).
  - Where would COD stop paying? A break-even district RTO rate (about 20% at base case, roughly 3 times this seller's average) is compared with each district's estimate (section 7).
- **Rules:**
  - **No COD restriction is recommended from this data alone.** Districts are labelled *candidate*, *watch* or *keep COD* at the base-case inputs. A district is restricted only after the test in section 8 measures c, only if it still clears break-even with c at the low end of its measured interval, and only if the prepaid-only arm beats control.
  - "No candidate district" is a valid result: keep COD. If section 5 passes, the test still runs in the top-risk band plus any candidate or watch district, to measure c. If section 5 fails, the test is a COD fee only, across all Easy Ship orders (section 8).
- **Outputs:** an SQL cleaning step with logged rules, an Excel calculator, a policy curve (COD orders switched vs RTO cost avoided vs delivered GMV lost), a 2-page memo and a test plan with a power calculation.

Sections 5–8 hold the statistical detail.

## 1. Business question
Every RTO pays forward shipping, reverse shipping and handling, and earns nothing. COD orders are refused or undeliverable far more often than prepaid ones: platform disclosures and logistics vendors report COD RTO at 7–13 times prepaid RTO (section 7). Moving the riskiest COD orders to prepaid saves that cost but loses the buyers who will not pay upfront.

The owner is a payments or checkout PM working with risk and logistics finance. The analyst's job is not to build a real-time fraud model. It is to:
- supply the **break-even rule** any risk score feeds into;
- show where this seller's orders sit against it;
- design the test that measures the one number nobody has: how many COD buyers complete a prepaid checkout (c).

**P&L:** the memo states whose contribution is used: the seller's under Easy Ship, or a platform that runs its own logistics. m and L (section 7) are that party's ₹ values.

This complements the returns-spike monitor rather than repeating it. Customer returns happen after delivery and belong to category teams. RTO happens before delivery and belongs to payments and logistics.

## 2. Data and design
- **Source:** Kaggle, "E-Commerce Sales Dataset" (thedevastator, uploaded 3 Dec 2022, re-uploaded from data.world), file `Amazon Sale Report.csv`.
  - 128,975 order lines and 120,378 orders, 31 Mar – 29 Jun 2022, ship country India.
  - Licence "Other (specified in description)", which is unclear, so the raw file is not redistributed (`data/` is git-ignored).
  - SHA-256 of the CSV: `ac9a366da5f3af418831fa53da9eebfc3b3838803e3774eec97dbcb291441beb` (zip: `2d174af66d3390f6bdd157fec4e29e076e3454ed6935f124510ccc66f85c459a`). Every analysis script (01–03) stops if the CSV's hash differs.
- **Pincode directory:** `pincode.csv` from github.com/dropdevrahul/pincodes-india (MIT; a copy of data.gov.in's All India Pincode Directory). It holds 157,126 post offices, 19,300 pincodes and 737 districts (732 distinct district names; five names occur in two states). SHA-256 `84af12fa29adddedfa9addcf46546000d89d2e2899b2993dc88050fafc8861e2`.
- **Restriction: merchant-fulfilled (Easy Ship) orders only.**
  - None of the 89,698 Amazon-fulfilled rows records a delivery outcome: 77,804 are "Shipped", 11,471 "Cancelled", 415 "Pending" and 8 "Shipping".
  - Delivery outcomes appear only on the 39,277 merchant rows, all of them "Standard" service.
- **Unit of analysis: the order.** No merchant order's lines carry two different statuses (0 of 36,376), so each order has one outcome. 93.6% of merchant orders have one line.
- **Period: orders dated 31 Mar – 31 May 2022.**
  - April and May merchant rows are 100.0% and 99.9% final. `00_status_check.py` counts "Returning to Seller" as not final; under section 3, which counts it as RTO, only 9 in-scope orders are unresolved.
  - June rows are 16.4% not final. RTOs take longer to resolve than deliveries, so June's resolved orders over-represent deliveries. June is excluded from the main analysis and used only in a sensitivity check.
- **Resolved orders in scope:** 22,186 (11,967 dated 31 Mar – 30 Apr; 10,219 in May).
- **There is no customer ID**, so repeat-refuser risk cannot be modelled.

## 3. Definitions and data-quality rules
Built in SQLite by `01_build.py` and `sql/01_clean.sql`. Every rule logs the rows it touches in `dq_log`.

| Term | Definition |
|---|---|
| **RTO** | Status "Shipped - Returned to Seller", "Shipped - Returning to Seller" (already on its way back) or "Shipped - Rejected by Buyer", in every analysis including the June check, except sensitivity check 2 |
| **Delivered** | Status "Shipped - Delivered to Buyer" |
| **Resolved order** | RTO or Delivered |
| **RTO rate** | RTO orders ÷ resolved orders |
| Excluded from the rate | Cancelled (before shipping; reported separately as a descriptive rate); Pending, Shipping, Picked Up, Out for Delivery (not final); Lost in Transit and Damaged (courier losses) |

**Assumption, stated up front:** "Returned to Seller" is treated as RTO (undelivered or refused). The data has no dictionary. If it also includes customer returns after delivery, RTO is overstated (section 9).

Rules:
1. Keep `Fulfilment = Merchant` and order dates up to 2022-05-31.
2. **Qty = 0 lines inside a resolved order** are items cancelled before dispatch. The order keeps its outcome. The line is logged and dropped before computing order value and category.
3. **Pincode → district.**
   - `01_build.py` normalises `pin = printf("%06d", CAST(ship-postal-code AS INTEGER))`. The raw CSV stores codes like `400081.0`. Codes that are not integers or not 6 digits become NULL and are logged.
   - Exact-duplicate directory rows are dropped.
   - The district is the **(StateName, District) pair** held by most of the pincode's post offices. Ties go to the alphabetically first (District, StateName). Districts are identified by this pair everywhere: shrinkage, the named list, scoring and clustering.
   - Pincodes mapping to 2+ districts (1,168 in the directory) and 2+ states (46) are counted in `dq_log`.
   - `01_build.py` asserts that at least 99% of resolved orders join to the directory. 0.8% do not.
4. **State.**
   - State is the StateName of the chosen pair.
   - Only orders with no directory match use `ship-state`. It is upper-cased, trimmed and mapped to the directory's names: NEW DELHI → DELHI; ORISSA → ODISHA; RJ → RAJASTHAN; PUNJAB/MOHALI/ZIRAKPUR → PUNJAB; JAMMU & KASHMIR → JAMMU AND KASHMIR; ANDAMAN & NICOBAR → ANDAMAN AND NICOBAR ISLANDS; DADRA AND NAGAR → THE DADRA AND NAGAR HAVELI AND DAMAN AND DIU. `01_build.py` asserts that every resulting state is in the directory list.
   - Orders with neither a match nor a ship-state (8) get state UNKNOWN and are left out of state-level tables.
5. **Order value** = the sum of `Amount` over lines with Qty ≥ 1.
   - Orders with value 0 (617, all single-line) are logged. They stay in RTO rates, but are not counted as COD orders in the policy curve: there is nothing to collect.
   - Amount is a line total.
6. **Order category** = the category of the order's highest-value line (ties: the first line in file order). Ethnic Dress, Blouse, Bottom and Saree map to Other. The number of multi-category orders (about 400) is logged.

## 4. Metrics
| Role | Metric | Why |
|---|---|---|
| **Primary** | RTO rate per resolved order, by district (shrunk towards its state group, section 6) | RTO is the cost the policy targets |
| Primary test statistic | **Lift:** the RTO rate of the May orders ranked top 20% by April-estimated risk ÷ May's overall RTO rate | Shows whether a geographic estimate predicts *future* orders, not just past ones |
| Secondary | RTO rate by order-value quartile, category and B2B flag (section 6) | Candidate risk factors for a test, never a policy on their own |
| Descriptive only | Cancellation rate; RTO rate by order week | Context; a cancellation costs little before shipping |
| Test metrics | Contribution per randomised customer, plus guardrails (section 8) | Not in this data |

## 5. Is geography a stable signal? (primary test)
1. **Fit on April only.** Fit the section-6 model to resolved orders dated 31 Mar – 30 Apr. Every quantity (κ, each group mean μ_g, the national rate) comes from April. The 18 named state groups are the fixed list in section 6.
2. **Score each May resolved order:**
   - if its district has April resolved orders, with the district's April posterior mean;
   - otherwise, if it has a district or a state, with its state group's April μ_g;
   - if its state is UNKNOWN, with the April national pooled rate.

   No order is ever scored with a raw state rate.
3. **Form the band from cells.** A cell is one district, plus one "no district" cell per state and one UNKNOWN cell. Cells with no May resolved orders are dropped.
   - Rank cells by score, highest first. Cells with equal scores form one block.
   - Add blocks in order. Every cell above the block that crosses 20% of May resolved orders gets weight w = 1.
   - Each cell in the crossing block gets w = (0.20·N_May − N_above) ÷ N_block, so the band holds exactly 20%.
   - Band RTO rate = Σ w·y ÷ Σ w·n over May orders.
4. **Lift** = band RTO rate ÷ May overall RTO rate (all May resolved orders).
   - Its 95% interval is the percentile interval of a **stratified cluster bootstrap**: 10,000 resamples. Every bootstrap in this plan creates its own `numpy.random.default_rng(20261230)` (PCG64). Within a resample it draws band cells first, then the rest, and groups are drawn in the fixed section-6 order.
   - Each resample draws, with replacement, G_band cells from the G_band band cells (w > 0, including the crossing block) and G_rest cells from the others. Each cell keeps its w, and both rates are recomputed.
   - Band membership is fixed by the April scores, so only May outcomes are resampled.
5. **Pass:** the 2.5th percentile of the bootstrap lifts is above 1 **and** G_band ≥ 10. With fewer than 10 band cells, the interval is unreliable: the result is reported as inconclusive and treated as a fail.

Also reported, descriptively, with no pass rule:
- **A state-only lift:** states are ranked by April μ_g with the same 20% rule. The resampling units are still cells, stratified by whether their state is in the band. This shows whether districts add anything beyond states.
- **The AUC** of the April score on May orders, with an unstratified cell bootstrap (same seed).
- **The state-heterogeneity Wald test** (section 6), on April–May.

**If the test fails,** the data do not show that geography is a stable signal for this seller. No geographic COD rule is recommended, and section 8's failure branch applies.

## 6. District estimates and declared secondary factors
**State groups (fixed now, from order volumes, not outcomes).** The 18 states with at least 300 resolved April–May orders each form their own group: MAHARASHTRA, KARNATAKA, UTTAR PRADESH, TAMIL NADU, TELANGANA, KERALA, DELHI, WEST BENGAL, ANDHRA PRADESH, GUJARAT, HARYANA, RAJASTHAN, MADHYA PRADESH, PUNJAB, BIHAR, ODISHA, ASSAM, UTTARAKHAND. All other states form one group, "Other". The list is the same in every window and every analysis.

**Shrinkage model (empirical Bayes, beta-binomial, maximum likelihood).**
- Each district d with at least 1 resolved order in the window: y_d ~ BetaBinomial(n_d, κ·μ_g, κ·(1 − μ_g)), where g is its state group.
- Maximise Σ_d `scipy.stats.betabinom.logpmf(y_d, n_d, κ·μ_g, κ·(1 − μ_g))` over logit(μ_g) and log κ, with `scipy.optimize.minimize` (L-BFGS-B).
  - Bound log κ to [ln 10, ln 1000].
  - Start at each group's pooled rate and κ = 100.
- Report whether κ̂ lies on a bound. An under-dispersed fit goes to 1000, so no negative or undefined case remains.
- μ_g estimates the mean of district rates in the group, so one metro does not set its neighbours' target.
- Posterior for district d: Beta(y_d + κ̂·μ̂_g, n_d − y_d + κ̂·(1 − μ̂_g)).
- **Uncertainty in κ and μ_g** is carried by a bootstrap:
  - B = 1,000 resamples (seed 20261230) of districts with replacement within each group, refitting (μ_g, κ) on each.
  - A district's tail probability P_d is the average over the B fits of its Beta tail probability, using its own observed (y_d, n_d).
  - The 5th–95th percentiles of κ_b are reported.
- Final estimates use April and May together. Districts with at least 30 resolved April–May orders are listed by name: about 123 districts and about 80% of resolved orders (exact figures from `01_build.py`). Other districts are reported through their state.

**Secondary factors, declared now** (April–May resolved orders):
- (a) **order-value quartile**: cut on orders with value > 0, right-closed bins. The ₹0 orders are a separate descriptive row, outside the test.
- (b) **category**: Set, kurta, Western Dress, Top, Other (rule 6).
- (c) **B2B** (constant within an order).

Each factor is tested by a logistic regression of RTO on that factor alone: `statsmodels` GLM Binomial with `cov_type="cluster"`. Clusters are districts, with each state's no-district orders forming one cluster. The p-value is the cluster-robust Wald test that all its coefficients are 0. The 3 p-values are corrected with **Benjamini–Hochberg at q = 0.10**. All three tests and the descriptive model use the same sample: orders with value > 0 and a known state. The 8 UNKNOWN orders would form one extra cluster wherever they are included.

**Descriptive model.** A logistic regression of RTO on state group (the 18 states plus Other), factors (a)–(c), the same clusters. "Geography survives adjustment" means the joint cluster-robust Wald test of the state coefficients has p < 0.05. It does not change any decision.

**State heterogeneity**, reported in section 5: the same clustered GLM on state group alone, with its Wald test.

`promotion-ids` is not used as a factor. It is present on 99.9% of resolved in-scope orders, and one free-financing (PLCC) tag appears on 99.5% of them. The rest of the string is a varying list of 222 promotion tokens with no dictionary.

## 7. From RTO rate to COD economics
Each district's RTO rate is a mix of COD and prepaid orders: r_d = s·r_c,d + (1 − s)·r_p,d. The data has no payment mode, so these inputs carry the economics.

| Input | Base | Range | Source |
|---|---|---|---|
| s: COD share of resolved orders | 0.72 | 0.40–0.90 | Meesho: 72% of shipped orders in H1 FY26 (prospectus, seen only in secondary reports). The range is an assumption: this seller's share is unknown, and Meesho is value commerce. |
| k: COD RTO ÷ prepaid RTO | 8.2 | 7.1–13 | Meesho FY25: 22.3% vs 2.72% (8.2). ClickPost: 37.5% vs 5.3% (7.1). Shipway: 26% vs under 2% (13 or more). Vendor figures, not audited. |
| c: share of COD buyers who complete a prepaid-only checkout | 0.5 | 0.2–0.8 | **No source.** The main unknown; the test in section 8 measures it. |
| λ = L ÷ m | 1.0 | 0.5–2.0 | **No source.** L = forward + reverse shipping + handling per RTO. m = contribution of a delivered COD order, net of forward shipping, COD collection cost and expected post-delivery customer returns, at the mean order value. Enter real ₹ values in the calculator. |
| δ: (COD collection cost − prepaid gateway fee per delivered order) ÷ m | 0 | −0.1 to 0.3 | **No source.** The payments team supplies ₹ values. |
| ρ: RTO of buyers forced to prepay ÷ the district's prepaid RTO | 1 | 1–3 | **Assumption.** Buyers who switch only because COD is blocked may refuse or fail delivery more often. |

Because r_c,d is roughly r_d ÷ s, **s drives the implied COD RTO; k matters mainly through r_p**.

**Main parametrisation (constant ratio):** with D = s·k + 1 − s, r_p,d = r_d ÷ D and r_c,d = k·r_d ÷ D.

**Both parametrisations assume the same COD share s in every district.** Where a district's true COD share is higher, r_c,d is overstated and the district is pushed towards *candidate*. Where it is lower, r_c,d is understated and the district is pushed towards *keep COD*.

**Break-even.** Per COD order, in units of m:
- keeping COD is worth 1 − r_c·(1 + λ);
- prepaid-only is worth c·[(1 + δ)(1 − ρ·r_p) − λ·ρ·r_p].

Under the main parametrisation, prepaid-only pays exactly when the district's RTO rate exceeds

**r_d\* = D·[1 − c·(1 + δ)] ÷ [(1 + λ)·k − c·ρ·(1 + δ + λ)].**

At the base case this is about **20.1%**, roughly 3 times this seller's overall rate of about 7%. In COD terms, a district at the threshold has r_c = k·r_d\* ÷ D ≈ 26.6%, and r_p ≈ 3.2%. `03_policy.py` recomputes r̄ (the national April–May RTO rate over resolved orders) and r_d\* from the build, and reports r_d\* at each range end. If c·(1 + δ) ≥ 1, switching always pays, and r_d\* is reported as 0.

**Sensitivity parametrisation (constant prepaid RTO).** Prepaid RTO is r_p = r̄ ÷ D in every district, and r_c,d = (r_d − (1 − s)·r_p) ÷ s, truncated at 0 (the number truncated is reported). The threshold is r_d\* = s·r_c\* + (1 − s)·r_p, with r_c\* = [1 − c·((1 + δ)(1 − ρ·r_p) − λ·ρ·r_p)] ÷ (1 + λ). It is about 18.7% at the base case. The COD break-even there is r_c\* ≈ 25.5%, with r_p = r̄ ÷ D ≈ 1.1%.

**Labels before the test.** Each named district gets P_d = P(r_d > r_d\*), computed exactly from the Beta CDF and averaged over the section-6 bootstrap. At the base-case inputs:
- **Candidate:** P_d ≥ 0.9.
- **Watch:** 0.5 ≤ P_d < 0.9.
- **Keep COD:** P_d < 0.5.

Descriptively, for each candidate and watch district, the memo reports:
- whether P_d ≥ 0.9 still holds at each range end of s, k, c, λ, δ and ρ;
- its break-even c, c\*_d = [1 − r_c,d·(1 + λ)] ÷ [(1 + δ)(1 − ρ·r_p,d) − λ·ρ·r_p,d], at the posterior mean (reported as 0 when it is ≤ 0).

**After the test** (section 8), the labels are recomputed:
- c is set to the lower end of its measured 98.3% interval;
- s is set to the control arm's measured COD share;
- λ and δ come from finance's ₹ values;
- k is set to the lower end, and ρ to the upper end, of their 98.3% intervals from the test. Both raise r_d\*, so both are conservative.
- P_d uses district posteriors re-estimated with the section-6 code on the same latest-3-months window that defines the section-8 (B) population.

Only districts inside the test population can become **restrict**, and only if P_d ≥ 0.9 then.

**Policy curve.** Named districts are ranked by posterior-mean r_d (April–May). Each state's unnamed districts and its no-district orders form one cell, at the order-weighted mean of their posterior means (no-district orders at μ̂_g). The 8 UNKNOWN orders are left out and counted. In every curve line, n_d and v̄_d are counted over orders with value > 0, while r_d uses all resolved orders. For each cumulative cut, the curve reports, per 1,000 resolved orders in scope:
- COD orders switched = s·n_d (₹0 orders excluded);
- RTO cost avoided = s·n_d·λ·(r_c,d − c·ρ·r_p,d);
- delivered GMV lost = s·n_d·v̄_d·[(1 − r_c,d) − c·(1 − ρ·r_p,d)], where v̄_d is the cell's mean order value;
- net change in contribution = s·n_d·[(1 + λ)(r_c,d − c·ρ·r_p,d) − (1 − c) + c·δ·(1 − ρ·r_p,d)].

Placed GMV lost, (1 − c)·s·n_d·v̄_d, is shown as a secondary line. The curve is drawn at the base case and at each range end.

**Tornado.** It shows the net change in contribution per 1,000 orders from prepaid-only in the **top-risk band**, moving one input (s, k, c, λ, δ, ρ) at a time across its range.
- The top-risk band always means the section-5 band, and its rate is the band's May RTO rate, which is out of sample.
- If section 5 fails, the tornado uses all Easy Ship orders at the May overall RTO rate, which is also out of sample.
- If any district is a candidate, the candidate set gets its own tornado, at the order-weighted April–May posterior mean of its districts (labelled in-sample).

The band's break-even c is reported with it: the number the test must beat.

**Fee and discount break-evens** (in the calculator). f and d are in units of m (₹ ÷ m). g\* assumes buyers who switch voluntarily for a discount have prepaid RTO r_p: ρ applies only to forced switchers.
- **COD fee f:** the largest share of COD buyers who can abandon before the fee loses money is a\* = f·(1 − r_c) ÷ [(1 + f)(1 − r_c) − λ·r_c]. This ignores switches to prepaid, which the test measures.
- **Prepaid discount d:** the share of COD buyers who must switch to prepaid for it to pay is g\* = (1 − s)·d·(1 − r_p) ÷ (s·[(1 + δ − d)(1 − r_p) − λ·r_p − 1 + r_c·(1 + λ)]).

## 8. Test design
One rule decides the population and arms. Section 5 and page 1 point here.
- **(A) Section 5 fails:**
  - no geographic rule and no restriction;
  - population: all customers reaching the payment step with an Easy Ship COD-eligible order;
  - arms: control vs COD fee; one comparison, two-sided α = 0.05.
- **(B) Section 5 passes:**
  - population: customers reaching the payment step with a delivery pincode in the top-risk band's districts or in any candidate or watch district. These are re-estimated with the same code on the latest 3 complete months before launch; this seller's 2022 band is used only to size the test. Districts in the crossing block are included in full. No-district and UNKNOWN cells are excluded.
  - arms: control (COD as now), COD fee, prepaid discount, prepaid only;
  - comparisons: each arm against control, Holm correction across 3, two-sided α = 0.05; intervals reported at the Bonferroni level (98.3%).

Then:
- **Unit:** the customer, randomised on first reaching the payment step, stratified by district. Pincode-cluster randomisation is the alternative if couriers or word of mouth could spill over between arms.
- **Primary metric:** contribution per randomised customer, in units of m, summed over the orders the customer places in the 14 days after first reaching the payment step (intention to treat).
  - A delivered COD order = 1, or 1 + f in the fee arm.
  - A delivered prepaid order = 1 + δ, or 1 + δ − d in the discount arm. The discount goes to every prepaid order in that arm, including buyers who would have prepaid anyway.
  - An RTO = −λ in every arm. The fee is not collected on an RTO, and a refunded prepaid order earns nothing.
  - A customer who places no order = 0.
- **Fixed before launch:** λ and δ from finance's ₹ values, and the fee f and discount d set by the payments team. Delivered and RTO orders per customer are also reported, so contribution can be recomputed at any λ.
- **Decision:** an arm is adopted for the population only if its contribution minus control's is positive and significant after Holm correction.
  - If more than one arm qualifies, the one with the highest point estimate is adopted. Ties within 0.01 m go to the least restrictive arm: fee, then discount, then prepaid-only.
  - For prepaid-only, significance is necessary but not sufficient. It is applied only to districts in the test population labelled **restrict** under section 7's after-test rule.
  - If the arm is significant but no district is restrict, or a district is restrict but the arm is not significant, no district is restricted.
- **Secondary metrics:**
  - c = 1 − (P_C − P_PO) ÷ C_C, where P is placed orders per customer and C_C is COD orders per customer in control. It assumes buyers who already prepay are unaffected; its interval comes from the delta method.
  - ρ̂ = (R_PO − R_C) ÷ [(P_PO − Pre_C)·r̂_p,C], where R is prepaid RTOs per customer, Pre_C is control's prepaid orders per customer and r̂_p,C is control's prepaid RTO rate. Its interval comes from the delta method. The simpler ratio of prepaid RTO rates between the two arms is reported as a test of ρ = 1 only, because it pulls ρ towards 1.
  - The control arm's COD share, which tests s.
- **Guardrails,** per randomised customer, with tolerances set by the payments team before launch:
  - orders placed in the 60 days after the test window;
  - customer contacts;
  - cancellations;
  - post-delivery customer returns.

  Placed-order conversion is a diagnostic, not a guardrail: in the prepaid-only arm it falls by about (1 − c)·s by design.
- **Power,** in randomised customers per arm:
  - n = (z₁₋α/₂ + z₀.₈₀)²·(σ₀² + σ₁²) ÷ δ_min², for prepaid-only against control, with α = 0.05/3 in (B) and 0.05 in (A).
  - Inputs are at the base case. r is the resolved-order-weighted May RTO rate over the (B) population's districts, or the May overall rate in (A). Then r_p = r ÷ D and r_c = k·r_p.
  - p is the share of randomised customers who place an order, from the platform. Its base value is 1, which gives a lower bound on n and days. Both mixtures put mass 1 − p at 0 and scale the masses below by p.
  - Control per customer is a mixture. With probability s: 1 w.p. 1 − r_c, −λ w.p. r_c. With probability 1 − s: 1 + δ w.p. 1 − r_p, −λ w.p. r_p.
  - Prepaid-only per customer is a mixture. With probability 1 − s, as control's prepaid buyers. With probability s: 0 w.p. 1 − c; 1 + δ w.p. c·(1 − ρ·r_p); −λ w.p. c·ρ·r_p.
  - δ_min is the intention-to-treat difference from a shift of Δc in c: s·Δc·[(1 + δ)(1 − ρ·r_p) − λ·ρ·r_p], for Δc = 0.10 (main) and also 0.05 and 0.20. In (A), δ_min = 0.05 m, using control's variance for both arms.
  - Days needed = (number of arms × n) ÷ (daily April–May resolved Easy Ship orders in the population ÷ p), assuming one order per customer. The p = 1 result is labelled a lower bound.
  - For pincode-cluster randomisation, n is multiplied by 1 + (m_p − 1) ÷ (κ̂ + 1), where m_p is the order-weighted mean orders per pincode. This is stated as a lower bound.
  - If the answer is impractical for one seller, the memo says the test needs platform-scale volume or a longer run.
- **A possible extra arm (not tested here):** NPCI's UPI consolidated circular provides for credit lines on UPI. This could give credit-constrained COD buyers a prepaid route. It is cited in the research report and not re-checked here.

## 9. Sensitivity checks and what would change my mind
Sensitivity checks, each reported beside the main result:
1. **Include June orders** with a resolved status (section 3 definitions; Returning to Seller counts as RTO). This shows the maturity bias the main analysis avoids.
2. **Narrow RTO:** remove Returning to Seller orders from both numerator and denominator. It changes few April–May orders and matters mainly in check 1.
3. **Constant prepaid RTO** instead of a constant ratio (section 7).
4. **Pincode ambiguity:** orders on pincodes that map to 2+ districts (about 1,350) are removed from district estimates and scored at state level.
5. **State-level policy:** each of the 18 states plus Other is labelled with P_g = P(rate > r_d\*), from a beta-binomial fit with states as units shrunk to the national mean (same code and thresholds). The policy curve is redrawn with states as cells.
6. **COD mix:** the top-risk band at s = 0.90 and other districts at 0.72, instead of one s everywhere.

**What would change my mind:**
- **If the lift's lower bound is at or below 1,** a stable geographic signal is not shown, so no geographic COD rule is recommended.
- **If the test's measured c**, at the low end of its interval, leaves no district with P_d ≥ 0.9 under section 7's after-test rule, then no district is restricted. The fee or discount arm is adopted only if it passes section 8's decision rule; otherwise COD is kept.
- **If the seller confirms that "Returned to Seller" includes post-delivery customer returns,** RTO is overstated and every figure must be recomputed without them.

## 10. Deliverables
- `00_status_check.py`, `00b_volumes.py`: the checks run before this plan was locked.
- `01_build.py` + `sql/01_clean.sql`: raw CSV → SQLite with `dq_log`.
- `02_rto.py`: the April → May test, shrinkage, secondary factors and the descriptive model → `results.json`.
- `03_policy.py`: r_d\*, labels, break-even c, policy curve, tornado, fee and discount break-evens, power.
- `COD_Calculator.xlsx`: inputs as blue cells, the district table, the policy curve and the tornado, all as live formulas.
- `MEMO.md` (2 pages), `TEST_PLAN.md`, `README.md`.

## 11. Limitations (stated up front)
- **One seller, one category family, one period.** The data is women's ethnic and western wear, April–May 2022. Read results as relative differences, not market rates.
- **Easy Ship only.** Which orders the seller ships itself may depend on region and stock, so results may not hold for Amazon-fulfilled orders.
- **No payment mode, costs or customer IDs.** The COD economics rest on the inputs and ranges in section 7, and three of them have no source.
- **One COD share for every district.** Where the true share differs, districts are pushed towards the wrong label (section 7).
- **Undocumented statuses.** "Returned to Seller" is assumed to mean RTO.
- **`promotion-ids` is not used.** Its meaning is undocumented: it is mostly absent on cancelled orders (2.6% of cancelled vs 60.3% of shipped Amazon-fulfilled rows), and one tag appears on 99.5% of resolved orders.
- **Data provenance:** a Kaggle re-upload of data.world data, with an unclear licence.
- **District mapping:** about 6% of directory pincodes map to more than one district.

## Change log
- **30 Dec 2026: first draft.**
- **30 Dec 2026: revised after the blind review** (no RTO rate by segment was seen).
  - **Section 5:**
    - the April fit covers every quantity;
    - band cells include no-district and UNKNOWN cells;
    - ties form blocks, and the crossing block is fractionally weighted, giving an exact 20%;
    - the bootstrap is stratified with a fixed seed and a percentile interval;
    - the pass rule requires G_band ≥ 10;
    - a failure is worded as "not shown".
  - **Section 6:**
    - shrinkage is now a beta-binomial maximum-likelihood fit with a fixed 18-state list, set from volumes;
    - a bootstrap carries the uncertainty in κ and μ_g;
    - the χ² tests became cluster-robust Wald tests;
    - the promotion factor was dropped (it is present on 99.9% of orders), so BH runs over 3 factors;
    - order-level rules were added for category and value.
  - **Section 3:**
    - districts are keyed by (state, district);
    - pincodes are normalised to 6 digits, with a join assert;
    - an explicit ship-state map and an UNKNOWN state;
    - Qty = 0 lines and ₹0 orders get their own rules;
    - Returning to Seller counts as RTO everywhere except sensitivity check 2.
  - **Section 7:**
    - the closed-form threshold r_d\* on the district rate replaces the 26.5% example, which fixed r_p at 3% instead of using each district's own r_p;
    - δ (payment cost) and ρ (converters' RTO) were added;
    - m and L are defined, and the P&L party is stated;
    - the constant-s assumption is disclosed;
    - "restrict" now happens only after the test;
    - GMV at risk became delivered GMV lost, and each curve metric has a formula;
    - the tornado is anchored on the top-risk band;
    - fee and discount break-evens were added.
  - **Section 8:**
    - the metric is per randomised customer, so it no longer conditions on placing an order;
    - the fee sign is fixed;
    - one population and arms rule replaces three conflicting ones;
    - the c estimator, the decision rule, the MDE, α and the variances are stated;
    - guardrails got tolerances, and conversion became a diagnostic;
    - the NPCI claim was softened.
  - **Section 2:** the Amazon-fulfilled status counts were corrected, the hash claim narrowed to scripts 01–03, and the volume script saved.
- **30 Dec 2026: second blind re-check** (18 findings, all applied; it re-derived every formula with sympy and confirmed every quoted volume and hash).
  - Restriction now needs both the section-7 district label and a significant prepaid-only arm.
  - The after-test values of k and ρ, the posterior window and the eligible districts are fixed.
  - Section 8 now has a tie rule between winning arms.
  - ρ has its own estimator.
  - p (payment-step conversion) enters the power calculation.
  - The policy-curve cells, the samples, the RNG, the f and d units, the state-level sensitivity, and the population and rates for sizing are all defined.
  - r_c at the threshold is corrected to 26.6%.
