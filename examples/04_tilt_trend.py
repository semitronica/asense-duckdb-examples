"""Is this sensor still tilting?

A real tilt trend is a slow drift. A sudden step means the sensor was moved, knocked or
re-mounted, and a straight line drawn through a step reports a "trend" that is not
there. So the example first splits the daily mean tilt into stable stretches wherever
it jumps more than STEP_DEG from one day to the next, then fits a line inside each
stretch that is long enough and reports the slope in degrees per year with a 95 %
confidence interval. An interval that includes zero means no steady tilt.

Tilt also follows temperature, so inside each stretch the part that follows the daily
temperature is removed before the fit. The interval treats days as independent; real
tilt is correlated from day to day, so read it as a lower bound on the uncertainty.
"""
import duckdb

from _data import VALID_TIME, files

STEP_DEG = 0.05      # a day-to-day jump bigger than this starts a new stretch
MIN_DAYS = 30        # shorter stretches are listed but not fitted

duckdb.sql(f"""
    create table daily as
    with d as (
        select date_trunc('day', make_timestamp(time * 1000)) as day,
               avg(theta / 2 ** 24) as theta_deg, avg(phi / 2 ** 24) as phi_deg, avg(tamb) as temp_c
        from read_parquet({files("data")!r})
        where {VALID_TIME}
        group by all
    ),
    j as (
        select *, coalesce(greatest(abs(theta_deg - lag(theta_deg) over w), abs(phi_deg - lag(phi_deg) over w)) > {STEP_DEG}, false) as step
        from d window w as (order by day)
    )
    select *, sum(step::int) over (order by day) as stretch, epoch(day) / (365.25 * 86400) as years from j
""")


def fit(stretch: int, axis: str) -> tuple[float, float, float]:
    """Slope (deg/year) and 95 % half-width of `axis` in one stretch, after removing its fit on temperature."""
    k, b = duckdb.sql(f"select regr_slope({axis}_deg, temp_c), regr_intercept({axis}_deg, temp_c) from daily where stretch = {stretch}").fetchall()[0]
    k, b = k or 0.0, b or 0.0
    slope, sxx, syy, n = duckdb.sql(f"""
        select regr_slope(y, years), regr_sxx(y, years), regr_syy(y, years), regr_count(y, years)
        from (select years, {axis}_deg - ({k} * temp_c + {b}) as y from daily where stretch = {stretch})
    """).fetchall()[0]
    se = (max(0.0, syy - slope**2 * sxx) / (n - 2) / sxx) ** 0.5
    return slope, 1.96 * se, k


stretches = duckdb.sql("""
    select stretch, min(day)::date as first, max(day)::date as last, count(*) as days,
           round(avg(theta_deg), 3) as theta_deg, round(avg(phi_deg), 3) as phi_deg
    from daily group by stretch order by stretch
""")
print(f"Stable stretches (a new one starts at each day-to-day jump over {STEP_DEG}°):")
print(stretches)

for stretch, first, last, days, *_ in stretches.fetchall():
    if days < MIN_DAYS:
        continue
    print(f"Stretch {stretch}, {first} to {last} ({days} days):")
    for axis in ("theta", "phi"):
        slope, half, k = fit(stretch, axis)
        verdict = "no steady tilt" if abs(slope) <= half else ("tilting" if slope > 0 else "tilting back")
        print(f"  {axis:>5}: {slope:+.4f} ± {half:.4f} °/year, temperature removed ({k:+.5f} °/°C): {verdict}")
