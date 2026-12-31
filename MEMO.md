# Memo: keep COD; test prepaid options where RTO is highest

**To:** the payments or checkout PM at a platform that controls COD eligibility · **Date:** 31 Dec 2026 · **Basis:** 22,186 resolved Easy Ship orders from one Indian apparel seller on Amazon.in, 31 Mar – 31 May 2022, with no payment mode, so the COD economics are modelled. RTO (return to origin) means the parcel came back undelivered. The plan was committed before any RTO rate was compared between places (`c328425`, amended `5fad8e6`; a dry-run amendment went in with the results, `319a03b`; all commit times are self-attested). Contribution is in m, one delivered COD order's contribution to whoever controls checkout, at assumed s, k, c, λ, δ, ρ. No ₹ saving is claimed.

1. **April 2022 estimates ranked May 2022 orders better than chance.** The 20% of May orders in the places April scored riskiest came back at **9.3%**, against **6.6%** overall: a **lift of 1.42** (95% interval 1.21–1.66; 294 band cells; passed). **In that band, at the base inputs, prepaid-only pays only if at least 78% of COD buyers would complete a prepaid checkout** (81% at the lift's lower bound). That figure is conditional on passing, so it is optimistic when the pass is marginal.
2. **No district is a candidate or on watch: 0 of 123 named districts, which hold 80% of orders** (ΣP = 0.05, the expected number above break-even). A district needs an RTO rate above 20.1%, about 2.9 times this seller's April–May rate of 6.9%. In the 2022 worked example the riskiest, Kamrup Metro (Guwahati), sits at 15.4% after shrinkage, with a 5% chance of being above 20.1%. The labels are conservative: none is detectable at these volumes, which does not prove none exists.
3. **Keep COD; test before restricting anywhere** (branch B, provisional on the ranking test passing again on the latest 3 months and on legal sign-off). In the top-risk band, compare control, a COD fee, a prepaid discount and prepaid-only. At least **1,267 randomised customers per arm** gives at least 80% power when the true c is 10 points from break-even. That measures c. Restricting would need a larger test: control would see only about 5 prepaid RTOs, so k and ρ would fall back to their conservative ends.

## Descriptive: why prepaid-only loses money at the assumed inputs
- **The band's rates:** at the base inputs (s 0.72, k 8.2, c 0.5, λ 1, δ 0, ρ 1), a 9.3% RTO rate means about 12.3% for COD and 1.5% for prepaid.
- **The trade-off:** switching saves the RTO loss on about 12% of COD orders but loses every delivered order from buyers who will not prepay. Net: **−193 m per 1,000 band orders**, or −218 at the lift's lower bound (conditional on passing).
- **What flips it:** moving one input at a time across its range, only c = 0.8 turns this positive (+16). Every other end stays between −52 and −403.
- **Lighter options:** a COD fee of 0.10 m pays while no more than 10.4% of COD buyers abandon. A prepaid discount of 0.10 m needs 32% to switch, and 0.20 m never pays. [COD_Calculator.xlsx](COD_Calculator.xlsx) recomputes all of this at your inputs.

## The test (full rules and fallbacks: plan, section 8)
- **Who:** payment-step customers with a delivery pincode in the band's districts or in any candidate or watch district, re-estimated on the latest 3 months. If that re-run fails, branch A applies: control against a COD fee on all COD-eligible Easy Ship orders.
- **How:** customers are randomised, stratified by district; the metric is contribution per randomised customer over 14 days (non-buyers count as 0). Welch t-tests are Holm-corrected. An arm is adopted only if it beats control significantly and breaches no guardrail; the highest qualifying arm wins. Prepaid-only applies only where the restriction rule below holds; elsewhere the better qualifying fee or discount arm applies, or control.
- **Size:** 5,066, 1,267 or 317 customers per arm detect a 5-, 10- or 20-point shift in c: 273, 68 or 17 days at this seller's band volume (a lower bound). The prepaid-only arm forgoes about 0.19 m per customer.
- **Legal:** in October 2025 the Consumer Affairs Minister announced an investigation into extra COD charges as a dark pattern. The fee arm needs legal sign-off, and the fee must be shown with the item price. If the fee is not cleared, A tests the discount and B drops the fee; if neither is cleared, B compares prepaid-only with control.
- **Who can run it:** only a party that controls checkout; Amazon-labelled forum replies (unverified) say an Easy Ship seller cannot switch COD off.

## Descriptive (no decision rests on these)
- **Shrinkage** pulls each district towards its state group's typical district. In the worked example, Kamrup Metro goes from 13.9% raw to 15.4% (Assam's typical district is 16.7%), and South Andamans from 18.6% to 11.2% on 43 orders.
- **States and ranking quality:** a state-only ranking gives a lift of 1.33 (1.14–1.56); its gap from 1.42 was not tested. The AUC is 0.58 (0.55–0.61). RTO is flat by order value: 7.2% to 6.7% across quartiles (p = 0.73).
- **Category and B2B** passed correction at q = 0.10 (adjusted p 0.08 each): Set 7.3% against Western Dress 5.8%; B2B 3.3% (6 of 180) against 6.9%. On fake outcomes these tests rejected 7–8% of the time at a nominal 5%, and the correction flagged a factor about 15% of the time when none mattered. Treat them as hints, not risk rules.
- **State-level tests (p ≈ 10⁻²¹) are not evidence:** on this data they reject 75% of the time with no state effect.

## Sensitivity
All six pre-registered checks give 0 candidate and 0 watch districts (states, for the state-level check): adding June (ΣP 0.03); narrower RTO (lift 1.42, 1.21–1.66); constant prepaid RTO (threshold 18.7%, ΣP 0.12); ambiguous pincodes at state level (lift 1.39, 1.19–1.62); state-level policy (largest P below 0.001); COD share 0.90 in the band (ΣP 0.001).

## Limitations, and what would change this
- **Evidence:** one seller, one category family (women's ethnic and western wear), Easy Ship only (a mix that may depend on region and stock), two months of 2022. The ranking held one month ahead; s and k come from other businesses and years.
- **Read rates as relative:** this seller's implied COD RTO (about 9%) is far below Meesho's 22.3%, so a platform's districts may sit nearer break-even.
- **Assumptions:** the COD share is the same in every district; c, λ and δ have no source, and ρ is an assumption; "Returned to Seller" means undelivered or refused (recompute everything if it includes post-delivery returns); districts follow a postal directory that predates Andhra Pradesh's 2022 split.
- **Untested, finer options:** buyer history, address checks, COD confirmation and partial advance payment. A rule by place also hits every buyer there who cannot prepay.
- **What would change this: restrict a district** only if prepaid-only is the best qualifying arm, and the district, inside the test population and re-estimated on current data, is at least 90% likely to be above break-even at the least favourable corner of the measured c, k and ρ intervals (k = 7.1 and ρ = 3 if control has fewer than 20 prepaid RTOs).
