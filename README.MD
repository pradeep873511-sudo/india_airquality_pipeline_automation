# India Air Quality Pipeline (PySpark)

An end-to-end data pipeline that pulls hourly air quality data for 40 Indian cities, cleans it with PySpark, builds summary tables, and produces a dashboard.

## Problem
Which Indian cities have the worst air, when is it worst, and how is it changing from September to December?

## Pipeline

Open-Meteo API  ->  data/raw (JSON)  ->  PySpark clean  ->  data/clean (Parquet)
                                                                  |
                  dashboard.html  <-  data/summary (CSV)  <-  PySpark summarise


| Step | Script | What it does |
|---|---|---|
| 1. Extract | extract_airquality.py | Downloads the last 92 days of hourly data for 40 cities and saves each response untouched |
| 2. Clean | clean_airquality.py | Flattens JSON to one row per city per hour, removes duplicates, empty values, negative readings and the incomplete last day, prints a cleaning report, writes Parquet |
| 3. Summarise | summarize_airquality.py | Builds daily-per-city, city ranking, hourly pattern and monthly trend tables as CSV |
| 4. Dashboard | build_dashboard.py | Builds a single HTML page with charts and insights |
| Runner | main_pipeline.py | Runs all steps in order, logs to pipeline.log, stops if a step fails |

## Data
- Source: Open-Meteo Air Quality API (free, no key).
- Pollutants: PM10, PM2.5, carbon monoxide, nitrogen dioxide, sulphur dioxide, ozone.
- Size: 89,280 raw rows (40 cities x 2,232 hours), 88,320 after cleaning.

## Data quality decisions
- Rows with empty values or negative readings are removed (none were found in this data, the checks are there for future runs).
- The last day is removed because it is only partly measured and includes forecast hours.
- Extreme values (for example PM10 above 1,200) are kept. They follow believable patterns, so they look like real events.
- After extraction, the runner checks that all 40 city files exist and stops if not.
- Every step overwrites its output, so re-running never creates duplicates.

## Key findings
Open dashboard.html for the latest insights: most polluted cities, monthly trend, hourly pattern and the share of Poor-or-worse days.

## Known limitations
- The data is modelled air quality, not sensor readings.
- Cities close together share one model value, so they can tie (for example Faridabad, Gurugram and Noida).
- Pollution levels use PM2.5 only with Indian PM2.5 bands. This is not the official AQI.
- The window moves with every run (last 92 days), so numbers change slightly. Use fixed start and end dates for a stable snapshot.
- The first and last months are partial.

## Run it
1. Install Python 3.13, Java 17 and pip install pyspark.
2. On Windows, put winutils.exe and hadoop.dll in C:\hadoop\bin (the scripts set HADOOP_HOME themselves).
3. Run python main_pipeline.py. The dashboard opens in your browser.

Tech: Python, PySpark, Parquet, CSV, HTML and SVG.

## Next steps
Run it daily with GitHub Actions, load the summaries into a warehouse such as BigQuery, add a fixed date range option.

Author: Pradeep K (linkedin.com/in/pradeep-kandukuri)