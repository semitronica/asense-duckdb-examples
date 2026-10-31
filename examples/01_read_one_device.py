"""What does this device's export hold, and over which dates?

Counts the records in every table with DuckDB, then reads the hourly `data` table
with Polars and shows its first rows with tilt and temperature in real units.
"""
import duckdb
import polars as pl

from _data import VALID_TIME, files, tables

print("Table        records   first (UTC)           last (UTC)")
for t in tables():
    n, first, last = duckdb.sql(f"""
        select count(*),
               min(make_timestamp(time * 1000)),
               max(make_timestamp(time * 1000))
        from read_parquet({files(t)!r})
        where {VALID_TIME}
    """).fetchall()[0]
    print(f"{t:<10} {n:>9}   {str(first)[:19]}   {str(last)[:19]}")

# The hourly records: tilt angles are stored x 2^24, temperature already in degC.
hourly = (
    pl.scan_parquet(files("data"))
    .filter(pl.col("time") > 1.6e12)
    .select(
        pl.from_epoch("time", time_unit="ms").alias("time_utc"),
        (pl.col("theta") / 2**24).alias("theta_deg"),
        (pl.col("phi") / 2**24).alias("phi_deg"),
        pl.col("tamb").alias("temp_c"),
    )
    .sort("time_utc")
    .collect()
)
print(f"\n{hourly.height} hourly records; the first five:")
print(hourly.head())
