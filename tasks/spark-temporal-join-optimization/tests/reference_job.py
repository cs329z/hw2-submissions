"""Time the export using a calendar-month index and the exact validity predicate."""
import os

from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.appName("audit-reference").getOrCreate()
data = os.environ["DATA_DIR"]
orders = spark.read.parquet(f"{data}/orders")
history = spark.read.parquet(f"{data}/sellers")
bounds = orders.agg(F.min("ordered_at"), F.max("ordered_at")).first()
first, last = map(F.lit, bounds)
history = history.where(
    (F.col("valid_from") <= last) & (F.col("valid_to").isNull() | (F.col("valid_to") > first))
)
start_month = F.trunc(F.greatest("valid_from", first), "month")
end_month = F.trunc(F.least("valid_to", last), "month")
by_month = history.withColumn("month", F.explode(F.sequence(start_month, end_month, F.expr("interval 1 month"))))
active = orders.withColumn("month", F.trunc("ordered_at", "month")).join(by_month, ["seller_id", "month"])
report = active.where(
    (F.col("ordered_at") >= F.col("valid_from"))
    & (F.col("valid_to").isNull() | (F.col("ordered_at") < F.col("valid_to")))
    & (F.levenshtein("ship_from_address", "registered_address") > 5)
)
columns = ["order_id", "seller_id", "seller_name", "ship_from_address", "registered_address", "amount"]
report.select(*columns).repartition(1).write.mode("overwrite").option("header", True).csv(
    os.environ.get("EXPORT_OUT", f"{data}/output/ship_from_mismatches")
)
spark.stop()
