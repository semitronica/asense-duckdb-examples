"""How loud is it by day, evening and night (Lden and Lnight)?

Works on the `env` table of an Asense Environmental Sensor export. Each record is a
10-second capture whose A-weighted average level is stored as `spl_avg_dba` (older
firmware: `spl_avg_uv`, in hundredths of a dB). In the Parquet export these fields sit
in `extra_json`, so the SQL reads them from there.

Lden and Lnight are energy averages, not plain averages: levels are turned into
energy (10^(L/10)), averaged and turned back. For Lden, evening levels (19-23 h) count
5 dB louder and night levels (23-07 h) 10 dB louder. Hours here are UTC; shift them to
local time for your site, and treat the result as an estimate from sampled captures,
not a measurement to any standard.

The ASENSE00000005 export has no `env` table (it is a tilt and vibration sensor), so on
that export this example says so and stops.
"""
import duckdb

from _data import VALID_TIME, files, tables

LDEN_SQL = """
    with c as (
        select (t - interval 7 hour)::date as day,                 -- a day runs 07:00 to 07:00
               dba,
               case when hour(t) between 7 and 18 then 0
                    when hour(t) between 19 and 22 then 5
                    else 10 end as penalty
        from captures where dba is not null
    )
    select day,
           count(*) as captures,
           round(10 * log10(avg(pow(10, (dba + penalty) / 10))), 1) as lden_dba,
           round(10 * log10(avg(pow(10, dba / 10)) filter (where penalty = 10)), 1) as lnight_dba
    from c
    group by day
    order by day
"""

if "env" not in tables():
    print("This export has no `env` table, so there are no noise levels to compute Lden or Lnight from.")
    print("Point ASENSE_DATA at an export of an Asense Environmental Sensor and run it again.")
else:
    duckdb.sql(f"""
        create or replace view captures as
        select make_timestamp(time * 1000) as t,
               coalesce(try_cast(json_extract_string(extra_json, '$.spl_avg_dba') as double),
                        try_cast(json_extract_string(extra_json, '$.spl_avg_uv') as double) / 100) as dba
        from read_parquet({files("env")!r})
        where {VALID_TIME}
    """)
    print(duckdb.sql(LDEN_SQL))
