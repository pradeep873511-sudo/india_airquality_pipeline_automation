import os
from pyspark.sql import SparkSession, functions as F

BASE = os.path.dirname(os.path.abspath(__file__))
RAW_PATH = os.path.join(BASE, "data", "raw", "*.json").replace("\\", "/")

os.environ["HADOOP_HOME"] = r"C:\hadoop"
os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]

spark = SparkSession.builder.appName("AirQualityExplore").getOrCreate()

raw = spark.read.option("multiLine", True).json(RAW_PATH)

pollutants = ["pm10", "pm2_5", "carbon_monoxide",
              "nitrogen_dioxide", "sulphur_dioxide", "ozone"]

# One row per city per hour
rows = raw.select("city", "hourly", F.posexplode("hourly.time").alias("pos", "time"))
for p in pollutants:
    rows = rows.withColumn(p, F.col("hourly")[p][F.col("pos")])
rows = rows.drop("hourly", "pos").withColumn("time", F.to_timestamp("time"))

total = rows.count()
print("Total rows:", total)
rows.printSchema()
rows.show(5)

print("Empty values per column:")
rows.select([F.count(F.when(F.col(c).isNull(), c)).alias(c) for c in rows.columns]).show()

print("Fully duplicate rows:", total - rows.dropDuplicates().count())
print("Duplicate city+time pairs:", total - rows.dropDuplicates(["city", "time"]).count())

rows.select(F.min("time").alias("first_hour"), F.max("time").alias("last_hour")).show(truncate=False)
rows.select(pollutants).describe().show()