"""At which frequencies does the device vibrate most, hour by hour?

Each hourly record carries the two largest spectral peaks per axis: their bin numbers
(nx1, nx2, ny1 ...) and their magnitudes (mx1, mx2, my1 ...). DuckDB turns those twelve
columns into one row per hour, axis and peak, converts each bin to Hz with the
device's bin step of odr / 1024 Hz, and counts which frequencies come up most often.

Magnitudes stay in the device's raw units: the dataset gives no conversion for them,
so compare them with each other, not with other sensors. Records with no peak hold 0.
On a stationary unit no frequency should dominate: the largest peak wanders.
"""
import duckdb

from _data import VALID_TIME, files

duckdb.sql(f"""
    create view hourly as
    select make_timestamp(time * 1000) as t, odr, nx1, nx2, ny1, ny2, nz1, nz2, mx1, mx2, my1, my2, mz1, mz2
    from read_parquet({files("data")!r})
    where {VALID_TIME} and odr > 0
""")
duckdb.sql("""
    create view peaks as
    select t, 'x' as axis, 1 as rank, nx1 * odr / 1024 as freq_hz, mx1 as magnitude from hourly
    union all select t, 'x', 2, nx2 * odr / 1024, mx2 from hourly
    union all select t, 'y', 1, ny1 * odr / 1024, my1 from hourly
    union all select t, 'y', 2, ny2 * odr / 1024, my2 from hourly
    union all select t, 'z', 1, nz1 * odr / 1024, mz1 from hourly
    union all select t, 'z', 2, nz2 * odr / 1024, mz2 from hourly
""")
n = duckdb.sql("select count(*) from peaks").fetchall()[0][0]
print(f"{n} peaks from the hourly records; the first six:")
print(duckdb.sql("select * from peaks order by t, axis, rank limit 6"))

print("Most common largest-peak frequency per axis, and the share of hours it wins:")
print(duckdb.sql("""
    with top as (select axis, freq_hz, magnitude from peaks where rank = 1 and magnitude > 0),
         mode_per_axis as (select axis, mode(freq_hz) as freq_hz from top group by axis)
    select m.axis,
           round(m.freq_hz, 3) as freq_hz,
           round(100 * avg((t.freq_hz = m.freq_hz)::int), 1) as share_pct,
           round(median(t.magnitude), 1) as median_magnitude
    from top t join mode_per_axis m using (axis)
    group by m.axis, m.freq_hz
    order by m.axis
"""))
