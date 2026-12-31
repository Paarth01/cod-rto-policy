# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

One self-contained `dashboard.html`: vanilla JavaScript and inline SVG, no framework, no build step, no network requests or web fonts. `05_dashboard.py` writes only the JSON data block inside the page, from `results.json`, the git-ignored `out/` tables and `cod_rto.db` (the policy-curve cells are rebuilt from its order rows), plus the plan's commits read from git history, so it needs a full clone, not a shallow one. Confirmed by the user on 2026-12-31 (React + Vite was offered and declined). Same stack as the author's `campaign-incrementality` dashboard; the visual world is deliberately its own (confirmed the same day).

## Users

- **Primary (confirmed):** hiring managers and recruiters for business-analyst and data-analyst internships, opening the dashboard from the GitHub README or a CV link and skimming it for one to three minutes on a laptop or a phone. Their job: judge quickly whether the author can turn messy operational data into a sound, honestly bounded business decision, and whether the interactivity is real.
- **Secondary:** a payments or checkout PM who wants to see where cash on delivery (COD) stops paying at their own assumptions (COD share, conversion, RTO cost). The page illustrates the method on one seller's 2022 data; it does not hold their data.

## Product Purpose

Answer "Where, if anywhere, does COD cost more than it earns, and how should that be tested?" for one Indian apparel seller's Amazon.in Easy Ship orders (31 Mar – 31 May 2022, 22,186 resolved orders), using rules locked in git before any RTO rate was compared between places. Success: within a minute the visitor knows the answer (keep COD everywhere; test prepaid options in the riskiest band first if the ranking test passes again on the latest 3 months and legal clears the test's arms; if the re-run fails or is inconclusive, test a COD fee against control on all COD-eligible orders), why it holds (no district is detectably above break-even), and how it moves when they change the economics; on a closer look, every number traces to `results.json`.

## Positioning

District RTO risk is estimated with empirical-Bayes shrinkage and validated out of time (April estimates scored May orders) before any economics is applied; the break-even is derived, not asserted, and every unknown input is a visible assumption with a range. The page recomputes the pre-registered district labels exactly in the browser (1,000 bootstrap refits) as the visitor moves the inputs. A typical RTO dashboard ranks places by raw return rate; this one asks whether any place is far enough above break-even to act on, and says plainly that none is.

## Operating Context

- Reached from the GitHub README or a CV; hosted on GitHub Pages at https://paarth01.github.io/cod-rto-policy/dashboard.html; also opened as a local file with no server or internet.
- Read alongside `MEMO.md` (two pages), `COD_Calculator.xlsx`, `TEST_PLAN.md`, `ANALYSIS_PLAN.md` (the locked plan) and `README.md`.

## Capabilities and Constraints

- Numbers come only from `results.json`, `out/` and `cod_rto.db` (plus the plan's commits from git); the page recomputes formulas (r_d*, district P_d and labels, break-even c, net change per 1,000 orders, fee and discount break-evens, test size) and must not invent data.
- The base inputs (s 0.72, k 8.2, c 0.5, λ 1, δ 0, ρ 1) give the pre-registered result; any other inputs are an illustration, not part of the plan, and must be labelled so.
- Terminology: RTO (return to origin) = returned to seller, on its way back, or rejected by the buyer; district labels are **candidate** (P_d ≥ 0.9), **watch** (0.5–0.9) and **keep COD**; "the band" is the riskiest 20% of May orders; c is the share of COD buyers who would prepay if COD were removed.
- Never call this Myntra data or a platform's data, never claim payment-mode data exists, and always state the dataset and dates.
- `ANALYSIS_PLAN.md` is never edited outside its change log.

## Evidence on Hand

- `results.json` (sections 5–9, versions and SHA-256 fingerprints), `out/districts.csv` (629 districts), `out/named_districts.csv` (123 districts with at least 30 orders), `out/may_cells.csv` (the May scoring cells), `out/boot_main.npz` (1,000 bootstrap fits), `MEMO.md`, `TEST_PLAN.md`, `COD_Calculator.xlsx`, plan commits `c328425`, `5fad8e6`, `319a03b`.
- Absent, and not to be fabricated: payment mode, costs or margins in rupees, customer IDs, district boundaries or map geometry, any platform's or Myntra's data, data after June 2022, measured prepaid conversion.

## Product Principles

1. Decision first, evidence one step away: the answer and the what-if lead; method and caveats are always reachable, never in the way.
2. Never overstate: keep "pre-registered result", "illustration at your inputs" and "descriptive" visibly distinct everywhere.
3. Interactive means the visitor can test the conclusion: every control changes a real computation or reveals real data.
4. Traceable: every figure maps to the scripts' output, and the page says so.
5. Works anywhere: offline, on a phone, by keyboard, with a screen reader, and on paper.

## Accessibility & Inclusion

WCAG 2.2 AA: keyboard operation of every control and chart, visible focus, sufficient text and non-text contrast in light and dark themes, no colour-only encoding, reflow to 320 px, reduced-motion support, and every chart's values available as text (a table view, or the key/value row beside it).
