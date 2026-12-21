import os
from pyspark.sql import SparkSession, functions as F
from pyspark.sql.window import Window

os.environ["HADOOP_HOME"] = r"C:\hadoop"
os.environ["PATH"] = r"C:\hadoop\bin;" + os.environ["PATH"]

BASE = os.path.dirname(os.path.abspath(__file__))
CLEAN_PATH = os.path.join(BASE, "data", "clean", "airquality").replace("\\", "/")
OUT_DIR = os.path.join(BASE, "data", "summary").replace("\\", "/")

spark = SparkSession.builder.appName("AirQualitySummary").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

clean = spark.read.parquet(CLEAN_PATH)


def category(c):
    return (F.when(c <= 30, "Good")
             .when(c <= 60, "Satisfactory")
             .when(c <= 90, "Moderate")
             .when(c <= 120, "Poor")
             .when(c <= 250, "Very Poor")
             .otherwise("Severe"))


# 1. One row per city per day
daily = (clean.groupBy("city", "date")
              .agg(F.round(F.avg("pm2_5"), 1).alias("avg_pm25"),
                   F.round(F.avg("pm10"), 1).alias("avg_pm10"),
                   F.round(F.max("pm2_5"), 1).alias("max_pm25"),
                   F.round(F.avg("nitrogen_dioxide"), 1).alias("avg_no2"),
                   F.round(F.avg("ozone"), 1).alias("avg_ozone"))
              .withColumn("category", category(F.col("avg_pm25"))))
daily = daily.cache()

# 2. City ranking (1 = most polluted)
city_rank = (daily.groupBy("city")
                  .agg(F.round(F.avg("avg_pm25"), 1).alias("avg_pm25"),
                       F.round(F.max("avg_pm25"), 1).alias("worst_day_pm25"),
                       F.sum(F.when(F.col("category").isin("Very Poor", "Severe"), 1)
                              .otherwise(0)).alias("very_poor_or_worse_days"),
                       F.count("date").alias("days"))
                  .withColumn("rank", F.dense_rank().over(Window.orderBy(F.col("avg_pm25").desc())))
                  .orderBy("rank"))

# 3. Average PM2.5 by hour of day (India time)
hourly = (clean.groupBy("hour")
               .agg(F.round(F.avg("pm2_5"), 1).alias("avg_pm25"))
               .orderBy("hour"))

# 4. Average PM2.5 by month
monthly = (clean.withColumn("month", F.date_format("date", "yyyy-MM"))
                .groupBy("month")
                .agg(F.round(F.avg("pm2_5"), 1).alias("avg_pm25"),
                     F.count("*").alias("hours"))
                .orderBy("month"))


def save(df, name):
    df.coalesce(1).write.mode("overwrite").option("header", True).csv(f"{OUT_DIR}/{name}")
    print(f"Saved {name}: {df.count()} rows")


save(daily, "daily_city")
save(city_rank, "city_ranking")
save(hourly, "hourly_pattern")
save(monthly, "monthly_trend")

print("\nMost polluted 10 cities (avg PM2.5)")
city_rank.show(10, truncate=False)
print("Cleanest 5 cities")
city_rank.orderBy("avg_pm25").show(5, truncate=False)
print("Average PM2.5 by hour of day")
hourly.show(24)
print("Average PM2.5 by month")
monthly.show()
print("City-days in each category")
daily.groupBy("category").count().orderBy(F.col("count").desc()).show()