import os
from pyspark.sql import SparkSession, functions as F

os.environ["HADOOP_HOME"] = r"C:\hadoop"
os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]

BASE = os.path.dirname(os.path.abspath(__file__))
RAW_PATH = os.path.join(BASE, "data", "raw", "*.json").replace("\\", "/")
CLEAN_PATH = os.path.join(BASE, "data", "clean", "airquality").replace("\\", "/")

spark = SparkSession.builder.appName("AirQualityClean").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

POLLUTANTS = ["pm10", "pm2_5", "carbon_monoxide",
              "nitrogen_dioxide", "sulphur_dioxide", "ozone"]

# Read and flatten: one row per city per hour
raw = spark.read.option("multiLine", True).json(RAW_PATH)
rows = raw.select("city", "fetched_at", "hourly", F.posexplode("hourly.time").alias("pos", "time"))
for p in POLLUTANTS:
    rows = rows.withColumn(p, F.col("hourly")[p][F.col("pos")])
rows = (rows.drop("hourly", "pos")
            .withColumn("time", F.to_timestamp("time"))
            .withColumn("fetch_date", F.to_date(F.substring("fetched_at", 1, 10)))
            .drop("fetched_at"))
rows = rows.cache()

# Cleaning, with a count after each rule
report = [("Raw rows", rows.count())]

step = rows.dropDuplicates(["city", "time"])
report.append(("After removing duplicate city+hour", step.count()))

step = step.dropna(subset=POLLUTANTS)
report.append(("After removing rows with empty values", step.count()))

step = step.filter(F.to_date("time") < F.col("fetch_date"))
report.append(("After removing the incomplete last day", step.count()))

no_negatives = F.lit(True)
for p in POLLUTANTS:
    no_negatives = no_negatives & (F.col(p) >= 0)
step = step.filter(no_negatives)
report.append(("After removing negative readings", step.count()))

clean = (step.withColumn("date", F.to_date("time"))
             .withColumn("hour", F.hour("time"))
             .drop("fetch_date"))

print("\nCLEANING REPORT")
for label, n in report:
    print(f"{label}: {n}")

print("\nTop 5 highest PM10 readings")
clean.select("city", "time", "pm10").orderBy(F.col("pm10").desc()).show(5, truncate=False)

print("Top 5 highest ozone readings")
clean.select("city", "time", "ozone").orderBy(F.col("ozone").desc()).show(5, truncate=False)

# Save the clean data
clean.write.mode("overwrite").parquet(CLEAN_PATH)
print("Saved clean data to", CLEAN_PATH)
print("Rows read back:", spark.read.parquet(CLEAN_PATH).count())