Extended-period robustness (Table S4, Section 4.7)

Run:  python extend.py <folder with events_v11_base.csv and master_daily.csv> <this folder>
      (from the top folder of File S1:  python extended/extend.py . extended)

Inputs
  master_daily_2017_2026.csv              Yahoo Finance daily prices and volumes (USDT, USDC, BTC) and DefiLlama supply, November 2017 to November 2026
  circle_attestation_dates_2018_2021.csv  Circle attestations with reporting dates from October 2018 to January 2021: reporting date, signature date in the text, PDF creation date, URL
  ../events_v11_base.csv, ../master_daily.csv   event sample and price snapshot of the main analysis

Outputs
  events_extended.csv          event list (main = main sample, added = added for this check) with CARs in bp
  extended_results.csv         Table S4, Panel A
  extended_nonevent_days.csv   Table S4, Panel A2 (CAR(-5,+5) on non-event days)

Added events: Circle attestations before April 2021, Tether's assurance report of 30 March 2021 and its attestations of May 2025 to October 2026.
Method: as in the main analysis (Bitcoin market model, estimation window -250 to -11 days, at least 50 observations, 21-day rule).
