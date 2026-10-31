"""How does raw vibration look hour by hour, and tilt day by day?

DuckDB unpacks the raw accelerometer packets (64 samples per packet, x, y and z
interleaved), converts counts to g and resamples them to one row per hour and axis:
the mean (close to zero here: these packets carry no gravity offset), the RMS about that
mean (vibration) and the peak-to-peak
range. Polars then resamples the hourly tilt records to daily means.
"""
import duckdb
import polars as pl

from _data import VALID_TIME, files

hourly = duckdb.sql(f"""
    with packets as (
        select time, scale, axyz, unnest(range(1, len(axyz) + 1)) as k
        from read_parquet({files("acc")!r})
        where {VALID_TIME}
    ),
    samples as (select time, scale, k, axyz[k] as count from packets)
    select time_bucket(interval 1 hour, make_timestamp(time * 1000)) as hour,
           ['x', 'y', 'z'][((k - 1) % 3) + 1] as axis,
           count(*) as samples,
           avg(count * scale * 2 ** -15) as mean_g,
           stddev_pop(count * scale * 2 ** -15) * 1000 as rms_mg,
           (max(count * scale * 2 ** -15) - min(count * scale * 2 ** -15)) * 1000 as p2p_mg
    from samples
    group by all
    order by hour, axis
""").pl()
print(f"{hourly.height} hour-and-axis rows from the raw packets; the first six:")
print(hourly.head(6))
print("\nMedian vibration RMS per axis, mg (a stationary unit: this is the sensor's noise floor):")
print(hourly.group_by("axis").agg(pl.col("rms_mg").median().round(3)).sort("axis"))

# Tilt: the hourly records store theta and phi x 2^24, in degrees.
daily = (
    pl.scan_parquet(files("data"))
    .filter(pl.col("time") > 1.6e12)
    .select(pl.from_epoch("time", time_unit="ms").alias("t"),
            (pl.col("theta") / 2**24).alias("theta_deg"), (pl.col("phi") / 2**24).alias("phi_deg"), "tamb")
    .sort("t")
    .group_by_dynamic("t", every="1d")
    .agg(pl.len().alias("records"), pl.col("theta_deg", "phi_deg", "tamb").mean())
    .collect()
)
print(f"\n{daily.height} days of tilt; the first five:")
print(daily.head())
