# Market reactions to stablecoin reserve disclosures (USDT, USDC)

Replication files for *Do Reserve Disclosures Move Stablecoin Markets? Event-Study Evidence from USDT and USDC* (Ham & Chun), FinTech manuscript fintech-4675558.

## Round 2 revision (manuscript v11)

| File | Contents |
|---|---|
| `stablecoin_master_v3.ipynb` | Full analysis. All earlier steps are retained; **STEP V11 reproduces every number in the v11 manuscript** (Tables 4–10, Figures 1–3) and cell V11e the hourly SVB figures (Section 4.5, Figure 4c). **STEP V15 draws Figures 1, 3 and 4** of the v11 manuscript and saves them in `stablecoin_research/revision/v11_figures/`; Figure 2 is drawn in STEP V11 (`Figure2_v10.png`). STEP V14b reports the routine USDT results without Tether's report of 29 April 2021, whose window contains the Coinbase Pro listing of USDT (Section 4.7; `T_without_2021_04_29.csv`). STEP V13e restricts each Circle report's posting delay to the window bounded by archived copies of Circle's listing pages (`circle_posting_windows.csv`, built by `build_posting_windows.py` from `listing_captures.csv` and `listing_pdf_links.csv`, collected with `collect_listing_pages.py`; Table S1g, Panels C and D), and STEP V13f reports minute USDC/USD prices on Bitstamp around Circle's SVB disclosure (`bitstamp_usdcusd_1m_20230309_13.csv`). STEP V12b relates the change in reserve composition from the issuer's previous report to CAR(−5,+5) and peg deviations (Section 4.4, Table S3c; `results/v11/T_composition_change.csv`). STEP V13b gives each proxy-dated USDC report its own posting delay with the sample fixed (Table S1g, Panel A), and STEP V13d repeats it with the 21-day selection rule reapplied to every assignment (Table S1g, Panel B); STEP V13c covers the daily USDC price and supply around SVB (Table S1h, Figure S1). Saved with the outputs of a complete run (Python 3.13.18, about 7 minutes). |
| `events_v11_base.csv` | Event sample of v11: 54 routine disclosures (USDT 15, USDC 39) and 7 stress observations, with the recoded quality index, the date type of every event, and a flag for proxy-dated Circle attestations. Tether's reserves report and assurance opinion as of 31 March 2021, released on 29 April 2021, is the first USDT event; the reserve breakdown of 13 May 2021 falls within 21 days of it and is an excluded candidate (cell V11). The `event_type` column keeps the labels of the submitted version; the positive/neutral labels used in the manuscript (Table 2, Table S1a) are the `label2` values assigned in the notebook (cell V10c) |
| `circle_attestation_dates_v11.csv` | Circle monthly attestations: reporting date, date printed in the report, PDF creation date, date used, dating method, first Internet Archive capture, and source URL |
| `dating_shift_0_10.csv`, `dating_reselect_0_10.csv` | USDC results with proxy dates shifted by 0–10 days, with the event set fixed and with the 21-day rule reapplied (Section 4.2, Table S1e); STEP V13 |
| `quality_codes_by_criterion.csv`, `quality_index_variants.csv` | Quality codes by criterion and H2 with index versions that omit the criteria requiring judgment (Table S2b); STEP V14 |
| `code_reports_by_rule.py`, `quality_codes_rule_based.csv`, `report_list.csv` | Rule-based script that codes the four criteria of the quality index from the text of each report, its output for the 52 reports, and the list of report files with their source URLs. The script was written after the authors' coding as a check on how the criteria were applied; it is not an independent coder. It gives the same codes for criteria (1) to (3) in all 52 reports and differs on criterion (4) in four Circle reports of 2021 (Table S2; index variant in Table S2b, STEP V14) |
| `reserve_composition.csv` | Graded reserve measures for the 44 reports of the sample with a breakdown by asset class: government, bank-deposit, and non-government shares (Section 4.4, Table S3); produced by STEP V12 of the notebook |
| `reserve_lines_circle.csv`, `reserve_lines_circle_other.csv`, `reserve_lines_tether.csv` | Line items copied from each Circle and Tether reserve report, with the stated totals they reconcile to |
| `tether_report_urls.csv` | Source URLs of Tether's consolidated reserves reports |
| `Supplementary_Tables_S1_S4.xlsx` | Supplementary Tables S1–S4 as submitted with the second revision (replaces `Supplementary_Tables_S1_S3.xlsx`): Table S1 (included events with date sources and event-level results; excluded candidates; market-news calendar; stress events with standardized CARs; dating-sensitivity, multiple-testing, and calendar-matched results; and, in S1f, the regressions, means, and event list of the 22-event sample without Circle's monthly attestations, cited in Sections 4.4 and 4.7), Table S2 (source-level quality coding with the basis for each code and the report file that was coded; S2b: index versions without the criteria requiring judgment), Table S3 (reserve composition by report with its line items and sources; graded-measure regressions), and Table S4 (extended period, July 2019 to October 2026). S1g reports the report-specific posting delays (Panel A: sample fixed; Panel B: 21-day rule reapplied) and S1h the daily USDC price and supply around SVB |
| `results/` | Tables and figures written by a complete run of the notebook (`results/v11`, `results/v11_figures`: this revision; files beginning with R and `results/v10`: earlier steps), including `results/v11/T_report_specific_delays.csv` and `results/v11/T_report_specific_reselect.csv` (Table S1g) |
| `extended/` | Extended-period robustness (Table S4): `python extended/extend.py . extended` |
| `requirements.txt` | Package versions used for the article (`pip install -r requirements.txt`) |
| `usdc_usd_hourly_bitstamp_svb.csv` | Hourly USDC/USD prices on Bitstamp, 10–12 March 2023 (UTC), from Bitstamp's public API |

Run `stablecoin_master_v3.ipynb` top to bottom with all CSV files in the same folder (Python 3.13 with the versions in `requirements.txt`). The run writes its tables and figures to `stablecoin_research/`, and they are identical to those in `results/`. The same files are submitted as Supplementary File S1.

## Round 1 revision (manuscript v10)

| File | Contents |
|---|---|
| `stablecoin_master_v2.ipynb` | Full analysis. Steps 1–11 reproduce the submitted version; STEP R contains the analyses requested by the reviewers; **STEP V10 reproduces every number in the revised manuscript** (Tables 4–9, Figure 2). Saved with outputs. |
| `events_v10_base.csv` | Rule-based event sample of the revised manuscript: 51 routine disclosures (USDT 15, USDC 36) and 7 stress observations from four episodes |
| `event_candidates_v10.csv` | Candidate events with sources, importance ranking, and the scenario used for alternative samples |
| `circle_attestation_dates_v10.csv` | Circle monthly attestations: reporting date, signature date in the text, PDF creation date, dating method, and source URL |
| `Supplementary_Tables_S1_S2_v10.xlsx` | Table S1 (included events with sources and event-level results; excluded candidates with reasons; market-news calendar; standardized CARs of stress events) and Table S2 (quality-index coding by criterion) |
| `supply_daily.csv` | Daily circulating supply of USDT and USDC (DefiLlama) |
| `btc_volume_daily.csv` | Daily Bitcoin price and volume (Yahoo Finance), used for market-adjusted abnormal volume |
| `master_daily.csv` | Daily price/volume snapshot (USDT, USDC, BTC; 2020-07-01 to 2025-04-29) used for all reported results |

## Submitted version (retained)

| File | Contents |
|---|---|
| `stablecoin_master_v1.ipynb` | Analysis of the submitted manuscript (22 events) |
| `event_list_v9.csv` | 22 events of the submitted manuscript with sources and event-level results; this is also the "22-event sample without Circle's monthly attestations" of Table S1f (sheet S1f of `Supplementary_Tables_S1_S3.xlsx`), whose results come from STEP R of the notebook (`R5_H2_revised.csv`, `R13_scenarios_summary.csv`) |


## How to run

Run `stablecoin_master_v3.ipynb` (round 2; it retains all earlier steps) top to bottom in Google Colab or local Python, with the CSV files in the same folder. With `USE_SNAPSHOT = True` (default) the notebook reads `master_daily.csv` from the same folder (and downloads it from this repository only if the file is not there) and reproduces the reported numbers exactly. In Colab, cell R00 can also download optional files (hourly USDC/USDT prices for the SVB weekend, daily high/low prices); these are used only in supplementary checks.

Software used for the reported results: Python 3.13, NumPy 2.5, pandas 3.0, SciPy 1.18, statsmodels 0.15, Matplotlib 3.11.
