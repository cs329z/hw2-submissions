"""Build deterministic point-in-time order fixtures from the version in effect at each sale."""
import os
import random

from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.appName("marketplace-history-fixture").getOrCreate()
data = os.environ.get("DATA_DIR", "/app/data")
seed = int(os.environ.get("SEED", 37))
rotating_sites = os.environ.get("HISTORY_PATTERN", "rotating") == "rotating"
rng = random.Random(seed)
seller_count = 6000
hot_sellers = rng.sample(range(seller_count), 4)
hot_versions = 18000
order_count = 650000
epoch = 1262304000000000  # 2010-01-01 in microseconds
day = 86400000000
c = F.col


def hash_mod(limit, *fields):
    return F.pmod(F.xxhash64(F.lit(seed), *fields), F.lit(limit))


def version_count():
    return F.when(c("seller_id").isin(hot_sellers), hot_versions).otherwise(
        2 + hash_mod(10, "seller_id")
    )


def effective_us(index):
    # Busy accounts deliver frequent registration snapshots, ordinary sellers rarely change.
    spacing = F.when(c("seller_id").isin(hot_sellers), day // 4).otherwise(365 * day)
    return F.lit(epoch) + index * spacing + hash_mod(day // 8, "seller_id", index)


def address_revision():
    if rotating_sites:
        # Reuse sites across the history without long runs at the same site.
        busy_revision = hash_mod(64, "seller_id", "version")
    else:
        busy_revision = F.floor(c("version") / 365)
    return F.when(c("seller_id").isin(hot_sellers), busy_revision).otherwise(c("version"))


def order_version():
    throughout_history = hash_mod(version_count(), "order_id", F.lit(3))
    if not rotating_sites:
        return throughout_history

    # Bursts occur at different points in the history of each busy seller.
    burst_width = 28 * 4
    burst_start = hash_mod(hot_versions - burst_width + 1, "seller_id", F.lit(6))
    in_burst = c("seller_id").isin(hot_sellers) & (hash_mod(10, "order_id", F.lit(7)) < 7)
    return F.when(in_burst, burst_start + hash_mod(burst_width, "order_id", F.lit(8))).otherwise(
        throughout_history
    )


history = (spark.range(seller_count, numPartitions=4).withColumnRenamed("id", "seller_id")
    .withColumn("versions", version_count())
    .withColumn("version", F.explode(F.sequence(F.lit(0), c("versions") - 1)))
    .withColumn("start_us", effective_us(c("version")))
    .withColumn("end_us", F.when(c("version") + 1 < c("versions"), effective_us(c("version") + 1)))
    .withColumn("address_revision", address_revision())
    .withColumn("seller_name", F.format_string("Seller %d, district %d", c("seller_id"), c("address_revision") % 7))
    .withColumn("registered_address", F.format_string("%d Market Street, Unit %d",
        hash_mod(9500, "seller_id", "address_revision") + 100, hash_mod(500, "address_revision", "seller_id") + 1))
    .cache())
history.select("seller_id", "seller_name", "registered_address",
    F.expr("timestamp_micros(start_us)").alias("valid_from"),
    F.expr("timestamp_micros(end_us)").alias("valid_to")
).write.mode("overwrite").parquet(f"{data}/sellers")

ids = F.array(*[F.lit(i) for i in hot_sellers])
orders = (spark.range(order_count, numPartitions=8).withColumnRenamed("id", "order_id")
    .withColumn("seller_id", F.when(hash_mod(100, "order_id") < 85,
        ids[hash_mod(4, "order_id", F.lit(1)).cast("int")])
        .otherwise(hash_mod(seller_count, "order_id", F.lit(2))))
    .withColumn("version", order_version())
    .join(F.broadcast(history), ["seller_id", "version"])
    .withColumn("span", F.coalesce(c("end_us") - c("start_us"), F.lit(200 * day)))
    .withColumn("offset_us", F.when(c("order_id") % 17 == 0, 0)
        .when(c("order_id") % 19 == 0, c("span") - 1)
        .otherwise(hash_mod(c("span"), "order_id", F.lit(4))))
    .withColumn("ordered_at", F.expr("timestamp_micros(start_us + offset_us)"))
    .withColumn("kind", hash_mod(100, "order_id", F.lit(5)))
    .withColumn("ship_from_address", F.when(c("kind") < 8,
        F.format_string("%d Distribution Center, Pier 17", hash_mod(99, "order_id") + 1))
        .when(c("kind") < 12, F.concat(c("registered_address"), F.lit(" BAY12")))
        .when(c("kind") < 20, F.concat(c("registered_address"), F.lit(" BAY1")))
        .otherwise(c("registered_address")))
    .withColumn("amount", (hash_mod(95000, "order_id") / 100).cast("decimal(8,2)")))
# Preserve replayed records in both the input and the expected multiset.
orders = orders.withColumn("copy", F.explode(F.when(c("order_id") % 71 == 0,
    F.array(F.lit(1), F.lit(2))).otherwise(F.array(F.lit(1))))).cache()
orders.select("order_id", "seller_id", "ordered_at", "ship_from_address", "amount"
    ).write.mode("overwrite").parquet(f"{data}/orders")

if "EXPECTED_OUT" in os.environ:
    # The generator selected the actual registration before choosing the order time.
    # Off-site addresses use a different street template. The suffix variants
    # add exactly six or five characters without other edits.
    orders.where(c("kind") < 12).select("order_id", "seller_id", "seller_name",
        "ship_from_address", "registered_address", "amount"
    ).repartition(1).write.mode("overwrite").option("header", True).csv(os.environ["EXPECTED_OUT"])
spark.stop()
