"""What does the vibration spectrum look like?

The `fft` table holds spectra the device computed itself: one record per axis, each a
list of 201 magnitudes. DuckDB unpacks them, converts each magnitude to g
(value x scale x 2^-15) and places bin i at i / 1024 x 50 Hz, as the Asense API does,
so the 201 bins cover 0 to about 9.8 Hz. It then takes the median spectrum per axis,
lists its strongest bins, and lists separately the single bins that stand far above
their own spectrum. A median is used because a few spectra hold one bin hundreds of
times above the rest, which would dominate an average. Bin 0 (the mean) is left out.
"""
import duckdb

from _data import VALID_TIME, files

duckdb.sql(f"""
    create view bins as
    with records as (
        select make_timestamp(time * 1000) as t, ['x', 'y', 'z'][axis + 1] as axis, scale, fft,
               unnest(range(1, len(fft) + 1)) as k
        from read_parquet({files("fft")!r})
        where {VALID_TIME}
    )
    select t, axis, k - 1 as bin, (k - 1) / 1024 * 50 as freq_hz, fft[k] * scale * 2 ** -15 * 1000 as mag_mg
    from records
""")
n, records = duckdb.sql("select count(*), count(distinct (t, axis)) from bins").fetchall()[0]
print(f"{records} spectra, {n} bins in all")

print("Median spectrum per axis: the five strongest bins (bin 0 left out)")
print(duckdb.sql("""
    with mean as (
        select axis, bin, freq_hz, median(mag_mg) as mag_mg from bins where bin > 0 group by all
    )
    select axis, bin, round(freq_hz, 3) as freq_hz, round(mag_mg, 4) as mag_mg
    from mean
    qualify row_number() over (partition by axis order by mag_mg desc) <= 5
    order by axis, mag_mg desc
"""))

print("How flat is it? Median magnitude across bins 1-200, per axis (mg):")
print(duckdb.sql("select axis, round(median(mag_mg), 4) as median_mg from bins where bin > 0 group by axis order by axis"))

print("Single-bin spikes: bins more than 100 times their own spectrum's median")
print(duckdb.sql("""
    with s as (select t, axis, median(mag_mg) as med from bins where bin > 0 group by all)
    select b.t, b.axis, b.bin, round(b.freq_hz, 3) as freq_hz, round(b.mag_mg, 1) as mag_mg, round(s.med, 3) as spectrum_median_mg
    from bins b join s using (t, axis)
    where b.bin > 0 and b.mag_mg > 100 * s.med
    order by b.mag_mg desc
"""))
