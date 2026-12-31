# Where might COD cost more than it earns? RTO by place, without payment-mode data

**[Open the interactive dashboard](https://paarth01.github.io/cod-rto-policy/dashboard.html)**: move the six assumptions and watch the break-even line and all 123 district labels recompute.

**Question.** A payments or checkout team can keep cash on delivery (COD), add a COD fee, offer a prepaid discount, or allow prepaid only. Where, if anywhere, does COD cost more than it earns, and how should that be tested?

**Answer.** Keep COD everywhere for now, and test prepaid options in the riskiest places first, if the ranking test passes again on the latest 3 months and legal clears the test's arms. If the re-run fails or is inconclusive, the plan instead tests a COD fee against control on all COD-eligible orders, with no targeting by place (legal fallbacks are in section 3 of [TEST_PLAN.md](TEST_PLAN.md)).
- **April 2022 estimates ranked May 2022 orders better than chance.** The riskiest 20% of May orders came back undelivered (RTO, return to origin) at 9.3%, against 6.6% overall. That is a lift of 1.42 (95% interval 1.21–1.66).
- **No district is detectably above break-even.** At the base inputs, a district needs an RTO rate above 20.1% (about 2.9 times the 6.9% April–May average) for prepaid-only to pay, and 0 of 123 named districts is a candidate or on watch. Under the plan, this data alone never justifies a restriction.
- **Even in the riskiest band, prepaid-only pays only if at least 78% of COD buyers would prepay** (81% at the lift's lower bound; the 78% is conditional on passing, so it is optimistic when the pass is marginal). That conversion is the one number nobody has, so the deliverable is a test to measure it ([TEST_PLAN.md](TEST_PLAN.md)).

**Why trust it:**
- **Pre-registered:** the analysis plan was committed in git before any RTO rate was compared between places (self-attested: see [Checking the pre-registration](#checking-the-pre-registration)).
- **Blind:** the code was run and reviewed blind on fake outcomes before a single run on the real ones (the change that records file hashes in `results.json` was made after the final dry run).
- **Reproducible:** every random step is seeded and no timestamp is written. On the author's machine, a rerun leaves `results.json` unchanged. From a fresh clone, its `versions` block differs unless Python is 3.12.7 and each hashed file has the line endings it ran with (see [Fingerprints](#checking-the-pre-registration)). A rerun on another machine has not been tested.

> **Data.**
> - **Orders:** Kaggle's "E-Commerce Sales Dataset" (thedevastator, 2022), a re-upload of one Indian apparel seller's Amazon.in order report, 31 Mar – 29 Jun 2022. Only the seller's own Easy Ship orders record a delivery outcome, so only those are used (22,186 resolved orders, 31 Mar – 31 May).
> - **Pincodes:** joined to districts with the India Post directory (data.gov.in, via github.com/dropdevrahul/pincodes-india).
> - **What it lacks:** **this is not a platform's data, and it has no payment mode, costs or customer IDs.** The COD economics therefore rest on stated assumptions with ranges, and three of them have no source.

## Start here

| File | What it is |
|---|---|
| [Interactive dashboard](https://paarth01.github.io/cod-rto-policy/dashboard.html) ([source](https://github.com/Paarth01/cod-rto-policy/blob/main/dashboard.html)) | Interactive dashboard: move the six assumptions and watch the break-even line and all 123 district labels recompute with the pre-registered method. Served by GitHub Pages. Its computations also work offline if you download the file and open it in a browser; its calculator link then needs `COD_Calculator.xlsx` in the same folder |
| [MEMO.md](MEMO.md) | The two-page decision memo |
| [COD_Calculator.xlsx](COD_Calculator.xlsx) | Excel calculator: edit the yellow inputs (COD share, conversion, RTO cost…) and every sheet recomputes. Its live district labels use the point fit, not the average over 1,000 bootstrap fits that the dashboard and the pre-registered labels use, so off the base inputs they can differ (at c = 0.8: 3 candidate and 25 watch, against 2 and 27) |
| [TEST_PLAN.md](TEST_PLAN.md) | The test to run before restricting COD anywhere, with the fields to fix before launch |
| [ANALYSIS_PLAN.md](https://github.com/Paarth01/cod-rto-policy/blob/main/ANALYSIS_PLAN.md) | The pre-registered plan, with its change log |
| [results.json](results.json) | The analysis results, written by the scripts, with the SHA-256 of the five pipeline files and of the plan (district tables are in the git-ignored `out/` and the workbook's Districts sheet) |

## Checking the pre-registration
```powershell
git log --format="%h %ad %s" --date=iso -- ANALYSIS_PLAN.md
```
- **`c328425`: plan locked.** Before it, only overall status counts (implying about 7% RTO overall), merchant maturity by month, pincode join coverage and resolved-order volumes had been computed (`00_status_check.py`, `00b_volumes.py`). Reviewers also saw order values by district and non-outcome fields such as promotion IDs, quantities and state spellings. No RTO rate by place had been computed.
- **`5fad8e6`: amended after a third blind review.** This came before any analysis script existed. Every change is in the plan's change log.
- **`319a03b`: the analysis, with one more amendment.** The code was first run on fake outcomes (`COD_SYNTHETIC`) and reviewed blind against the plan. The findings from that dry run (two calibration warnings and five clarifications) went into the change log before the single real run. **That entry was committed together with the results**, so its earlier timing rests on the change log and the commit message alone.
- **Commit times** are local and set by the author, so the whole order is self-attested. The data has been public since 2022: the lock fixes the analysis choices, and does not claim the results were unknown.

**Fingerprints and line endings.** `results.json` records the SHA-256 of the five pipeline files (`01_build.py`, `sql/01_clean.sql`, `common.py`, `02_rto.py`, `03_policy.py`) and of the plan as they ran. The last bullet of the plan's change log says `results.json` records the SHA-256 of "every script"; that means these five pipeline files. The pre-lock scripts `00_status_check.py` and `00b_volumes.py` are not hashed; the lock commit `c328425` fixes their contents. The `01_build.py` and `sql/01_clean.sql` hashes are taken when `02_rto.py` or `03_policy.py` write `results.json`, not when `cod_rto.db` was built, and nothing checks that the database was built by those files. Four of the six hashed files (`common.py`, `02_rto.py`, `03_policy.py`, `ANALYSIS_PLAN.md`) had Windows (CRLF) line endings on disk; `01_build.py` and `sql/01_clean.sql` had LF. Git stores all six with LF. The committed copies match every recorded hash once CRLF is restored in those four files only. No single `core.autocrlf` setting gives that mix: with `true`, `01_build.py` and `sql/01_clean.sql` stop matching; with `false` or `input`, the other four do. Line endings do not change any computed number.

## Reproducing the results
Python 3.12.7 (`results.json` records the patch version); the pinned packages are in `requirements.txt`. The scripts import statsmodels through `statsmodels.genmod`, because `import statsmodels.api` fails with pandas 3.0.2.

**1. Get the data.** Neither file is redistributed here (`data/` is git-ignored), so create the folder first:
```powershell
New-Item -ItemType Directory -Force data/raw
```
- **Orders:** download the zip from [kaggle.com/datasets/thedevastator/unlock-profits-with-e-commerce-sales-data](https://www.kaggle.com/datasets/thedevastator/unlock-profits-with-e-commerce-sales-data). This needs a free Kaggle account. Save it as `data/raw/archive.zip`. The link is not pinned to a dataset version; if the upload ever changes, the hash check below stops the analysis scripts.
- **Pincodes:** the URL is pinned to the upstream commit that last changed `pincode.csv` (`d262069`, 5 May 2024).
```powershell
Invoke-WebRequest https://raw.githubusercontent.com/dropdevrahul/pincodes-india/d26206918dd2fb9f155bfba18de0421bd5fa0ca8/pincode.csv -OutFile data/raw/pincode.csv
```
- **The checks:** every analysis script stops if either file's SHA-256 differs from the plan. `Amazon Sale Report.csv` (inside the zip) is `ac9a366d…`; `pincode.csv` is `84af12fa…`.

**2. Install.** `openpyxl` is needed only by `04_calculator.py`. It is not in `requirements.txt`, which was pinned before the analysis ran.
```powershell
pip install -r requirements.txt openpyxl==3.1.5
```

**3. Run in order** (about 2 minutes in all):
```powershell
python -I 01_build.py
```
```powershell
python -I 02_rto.py
```
```powershell
python -I 03_policy.py
```
- `01_build.py` builds `cod_rto.db` (SQLite) with a logged `dq_log`, then asserts the plan's data rules.
- `02_rto.py` runs the April → May test, the shrinkage fit and the secondary factors.
- `03_policy.py` computes the economics, the test size and the six sensitivity checks.
- Both analysis scripts write `results.json` and the `out/` tables. On the author's machine a rerun leaves `results.json` unchanged (`git diff` is empty). From a fresh clone, `git diff` also shows changed `versions` hashes for any file whose line endings differ from those it ran with (see [Fingerprints](#checking-the-pre-registration)).

**4. Rebuild and check the calculator.**
```powershell
python -I 04_calculator.py
```
Open the workbook in Excel and save it, so Excel stores the calculated values. `--check` then compares the key live values at the base inputs: thresholds, the point-fit district P and labels, tornado, fee and discount break-evens, test size and the policy curve. District P and the labels are checked against a point-fit recomputation in Python, the rest against `results.json`, and every sheet is scanned for Excel errors. It needs only committed files, so it also runs from a fresh clone:
```powershell
python -I 04_calculator.py --check
```

**5. Optional dry run on fake outcomes.** It writes `results_synthetic.json` and `out_synthetic/` and never touches the real results, as long as `COD_SYNTHETIC` is a non-empty integer seed. If it is empty or unset, the scripts run the real analysis and write `results.json` and `out/`:
```powershell
$env:COD_SYNTHETIC = "1"; python -I 02_rto.py; python -I 03_policy.py; Remove-Item Env:COD_SYNTHETIC
```

**6. Rebuild the dashboard's data.** `05_dashboard.py` rewrites only the JSON block inside `dashboard.html`, from `results.json`, `out/` and `cod_rto.db` (step 3). It reads the plan's commits from git, so it needs the full history, not a shallow clone. Adding `--fixtures` also rewrites `checks/fixtures.json`:
```powershell
python -I 05_dashboard.py
```

**7. Test the dashboard.** This needs only `dashboard.html` and the committed `checks/fixtures.json`, so it runs from a fresh clone (Node 16 or later). It checks the page's formulas against the Python ones at 141 input sets:
```powershell
node checks/dashboard_parity.js
```

## Method in brief
- **Outcome:** an order is RTO if returned to seller, on its way back, or rejected by the buyer, and delivered if delivered to the buyer. Cancelled, lost and damaged orders are left out.
  - Only orders with a final status count. June is excluded, because its RTOs had not finished returning.
  - Each pincode maps to the district holding most of its post offices (ties go alphabetically).
- **Did April's district risk rank May's orders?**
  - District RTO is shrunk towards each state group by an empirical-Bayes beta-binomial fit, estimated on April only.
  - It scores May's orders. The riskiest 20% (the band) is compared with all May orders, with a stratified cluster bootstrap for the interval.
- **COD economics:** the data has no payment mode, so each district's RTO rate is split into COD and prepaid parts using an assumed COD share s and COD-to-prepaid RTO ratio k.
  - Prepaid-only pays where the district rate exceeds r_d\* = D·[1 − c(1 + δ)] ÷ [(1 + λ)k − cρ(1 + δ + λ)], with D = s·k + 1 − s.
  - Districts are labelled by the probability of being above r_d\*, averaged over 1,000 bootstrap refits.
- **Test design:** customers are randomised at the payment step, and the metric is contribution per randomised customer. The test is sized to measure c.

## How the work was checked
Every reviewer and verifier below was an AI agent, not an independent person (see [how this was built](#data-licence-and-how-this-was-built)).
- **The plan:** two blind four-lens reviews, with every finding checked by an adversarial verifier, and a consistency re-check after each rewrite. No reviewer saw an outcome by place.
- **The code:** a dry run on synthetic outcomes, then a blind code review against the plan, 13 fixes in all. The dry run and review caught two miscalibrated tests: the state-level tests reject 75% of the time with no state effect, and the secondary-factor tests 7–8% at a nominal 5%. Both are reported only with warnings.
- **The calculator:** `--check`, which runs from a fresh clone and compares the key live values at the base inputs (thresholds, the point-fit district P and labels, tornado, fee and discount break-evens, test size and the policy curve), and a blind stress test at non-base inputs and edge cases (19 confirmed findings, all fixed before commit `faa117c`; the test cases are not in the repo).
- **The memo:** every number fact-checked against `results.json` and `out/`.
- **The dashboard:** its formulas match the Python ones in 13,400 comparisons at 141 input sets (`checks/dashboard_parity.js`). On every load it recomputes 12 groups of results at the base inputs and compares them with values copied into the page from `results.json` and, for the 123 district P_d values, from `out/named_districts.csv` (the "Self-check 12/12" chip). A blind four-part review (numbers and claims, interaction logic, accessibility, build and test) with an adversarial verifier per part confirmed 48 findings, all fixed, and a separate design review checked it against its chosen visual direction.

## What I would do differently
- **Lock the plan publicly** (OSF or AsPredicted, or a public repo push) before any outcome is seen, so that its timestamp is not self-attested.
- **Commit the analysis code on its own** before the real run, separately from the results.
- **Get payment-mode data.** With it, the COD share and the COD-to-prepaid RTO ratio become measurements instead of assumptions.

## Limitations
- **Narrow evidence:**
  - one seller, one category family (women's ethnic and western wear), two months of 2022;
  - Easy Ship orders only, whose mix may depend on region and stock;
  - the ranking is shown to hold one month ahead;
  - s and k come from other businesses (Meesho's disclosures, logistics vendors) and other years.
- **Read the rates as relative:** this seller's implied COD RTO (about 9%) is far below Meesho's 22.3%.
- **Assumptions:**
  - the COD share is the same in every district;
  - "Returned to Seller" means undelivered or refused (the data has no dictionary);
  - districts follow a postal directory that predates Andhra Pradesh's 2022 split.
- **The labels are conservative:** "no candidate district" means none is detectable at these volumes.
- **Who can act:** an Amazon Easy Ship seller cannot switch COD off, according to unverified seller-forum replies. The recommendation is addressed to whoever controls checkout.

## Data, licence and how this was built
- **Data:** the order data's licence is unclear ("Other"), so neither raw file is redistributed. `results.json`, `out/` (git-ignored), the workbook and `dashboard.html` hold aggregates derived from it (`dashboard.html` embeds per-district order and RTO counts and the 1,000 bootstrap fits).
- **Licence:** code and documents in this repository are under the MIT licence ([LICENSE](LICENSE)). It does not cover the order data or the pincode directory, which are not redistributed here.
- **How it was built:** with an AI coding agent. The commits carry `Co-Authored-By` trailers, and the author directed, reviewed and checked the work.
