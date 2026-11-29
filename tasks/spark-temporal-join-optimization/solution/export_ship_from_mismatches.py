"""Merge each seller's registrations and orders in effective-time order."""
import os

from pyspark.sql import SparkSession, Window, functions as F

spark = SparkSession.builder.appName("ship-from-mismatches").getOrCreate()
data = os.environ.get("DATA_DIR", "/app/data")
orders = spark.read.parquet(f"{data}/orders")
history = spark.read.parquet(f"{data}/sellers")

changes = history.select(
    "seller_id", F.col("valid_from").alias("at"), F.lit(0).alias("kind"),
    F.struct("seller_name", "registered_address", "valid_to").alias("registration"),
)
sales = orders.withColumnRenamed("ordered_at", "at").withColumn("kind", F.lit(1))
timeline = changes.unionByName(sales, allowMissingColumns=True)
# At the same instant, apply the registration before processing any sales.
window = Window.partitionBy("seller_id").orderBy("at", "kind").rowsBetween(
    Window.unboundedPreceding, Window.currentRow
)
active = timeline.withColumn("current", F.last("registration", ignorenulls=True).over(window))
report = active.where(F.col("kind") == 1).select("*", "current.*").where(
    (F.col("valid_to").isNull() | (F.col("at") < F.col("valid_to")))
    & (F.levenshtein("ship_from_address", "registered_address") > 5)
)
columns = ["order_id", "seller_id", "seller_name", "ship_from_address", "registered_address", "amount"]
report.select(*columns).repartition(1).write.mode("overwrite").option("header", True).csv(
    os.environ.get("EXPORT_OUT", f"{data}/output/ship_from_mismatches")
)
spark.stop()
