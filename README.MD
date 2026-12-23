# India Air Quality Pipeline (PySpark)

An end-to-end automated data pipeline that pulls hourly air quality data for 40 Indian cities, cleans it with PySpark, builds summary tables, generates a dashboard, and delivers a daily email report with updated metrics.

## Problem
Which Indian cities have the worst air, when is it worst, and how is it changing across recent months (September to December)?

## Pipeline

Open-Meteo API  ->  data/raw (JSON)  ->  PySpark clean  ->  data/clean (Parquet)
                                                                  |
  Email Report  <-  dashboard.html  <-  data/summary (CSV)  <-  PySpark summarise

| Step | Script / Component | What it does |
|---|---|---|
| 1. Extract | extract_airquality.py | Downloads the last 92 days of hourly data for 40 cities and saves each response untouched |
| 2. Clean | clean_airquality.py | Flattens JSON to one row per city per hour, removes duplicates, empty values, negative readings, and the incomplete last day; prints a cleaning report and writes Parquet |
| 3. Summarise | summarize_airquality.py | Builds daily-per-city, city ranking, hourly pattern, and monthly trend tables as CSV |
| 4. Dashboard | build_dashboard.py | Builds a single HTML page with charts and insights |
| 5. Notify | send_report.py (or email step) | Sends a daily email digest with key findings and attaches/links the updated dashboard.html report |
| Runner | main_pipeline.py | Runs all steps in order, logs to pipeline.log, halts on failure, and triggers email delivery on success |

## Automation & Delivery
- *Daily scheduled runs:* Configured to execute automatically once per day so the rolling 92-day window and summaries stay current without manual intervention.
- *Automated email report:* Dispatches a daily summary containing top polluted cities, monthly/hourly highlights, and the latest report artifact.
- *Failure safety:* Halts downstream steps if extraction validation (all 40 city files) or PySpark transformations fail, avoiding stale or broken email dispatches.
- *Idempotent outputs:* Every stage overwrites its target output so retries and scheduled reruns do not duplicate records.

## Data
- *Source:* Open-Meteo Air Quality API (free, no API key required).
- *Pollutants:* PM10, PM2.5, carbon monoxide, nitrogen dioxide, sulphur dioxide, ozone.
- *Size:* 89,280 raw rows (40 cities x 2,232 hours), 88,320 after cleaning.

## Data quality decisions
- Rows with empty values or negative readings are removed (none were found in this dataset; checks remain active for future runs).
- The last day is removed because it is only partly measured and includes forecast hours.
- Extreme values (for example, PM10 above 1,200) are retained when they follow believable temporal patterns consistent with real events.
- After extraction, the runner verifies all 40 city files exist before invoking Spark.
- Every step overwrites its output so re-running never creates duplicates.

## Key findings
Check your daily email digest or open dashboard.html for the latest insights: most polluted cities, monthly trend, hourly pattern, and the share of Poor-or-worse days.

## Known limitations
- Data represents modelled air quality rather than ground-truth sensor readings.
- Nearby cities can share a model grid cell and tie (for example, Faridabad, Gurugram, and Noida).
- Pollution tiers use PM2.5 only with Indian PM2.5 bands; this is not the official CPCB AQI.
- The rolling 92-day window shifts with every daily run; use fixed start and end dates for reproducible comparisons.
- Boundary months in the window can be partial.

## Run it
1. Install Python 3.13, Java 17, and pip install pyspark.
2. On Windows, place winutils.exe and hadoop.dll in C:\hadoop\bin (the scripts set HADOOP_HOME automatically).
3. Configure environment variables or secrets for SMTP / email credentials and recipient addresses (never commit credentials to Git).
4. Run python main_pipeline.py for an on-demand run and report dispatch, or let your scheduler trigger it daily.

*Tech:* Python, PySpark, Parquet, CSV, HTML, SVG, SMTP / Scheduled Automation.

## Next steps
- Move scheduling and secrets management to GitHub Actions (or a cloud cron worker) with run-status alerts.
- Load summary tables into a warehouse such as BigQuery for historical partitioning.
- Add optional fixed date-range parameters and email-alert thresholds (for example, trigger an extra notice when Severe days spike).

##Evidence
- <img width="887" height="772" alt="image" src="https://github.com/user-attachments/assets/6cf3029c-b1ae-481b-9ff3-2a92ef94b280" />

- <img width="946" height="917" alt="image" src="https://github.com/user-attachments/assets/0a9ae058-6250-443d-83cd-0a2e30fadd4d" />

- <img width="916" height="902" alt="image" src="https://github.com/user-attachments/assets/d666b042-7b1f-4641-b694-c76e0e0a6472" />

- <img width="912" height="352" alt="image" src="https://github.com/user-attachments/assets/4de19fa8-5a54-4ae0-8c36-4db8b729e1f6" />

- <img width="1600" height="494" alt="image" src="https://github.com/user-attachments/assets/7a2f8692-efe6-4283-8c8c-a7f0d6f1ee96" />

Author: Pradeep K (linkedin.com/in/pradeep-kandukuri)
