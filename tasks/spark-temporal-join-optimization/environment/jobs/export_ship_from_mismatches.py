"""Export orders whose shipping address differs from the registration in effect at sale."""
import os

from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.appName("ship-from-mismatches").getOrCreate()
data = os.environ.get("DATA_DIR", "/app/data")
orders = spark.read.parquet(f"{data}/orders")
history = spark.read.parquet(f"{data}/sellers")

active = orders.join(history, "seller_id").where(
    (orders.ordered_at >= history.valid_from)
    & (history.valid_to.isNull() | (orders.ordered_at < history.valid_to))
)
report = active.where(F.levenshtein("ship_from_address", "registered_address") > 5)
columns = ["order_id", "seller_id", "seller_name", "ship_from_address", "registered_address", "amount"]
report.select(*columns).repartition(1).write.mode("overwrite").option("header", True).csv(
    f"{data}/output/ship_from_mismatches"
)
spark.stop()
