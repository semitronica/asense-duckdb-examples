# asense-duckdb-examples

Short, runnable examples of reading Asense sensor data with [DuckDB](https://duckdb.org) and [Polars](https://pola.rs), straight from Parquet. They run on the public export of one reference sensor, ASENSE00000005, and work the same on any Parquet export of your own devices, because every export uses the same folder layout and columns.

## The data

Get the ASENSE00000005 export (one folder per table, `data/<table>/part-NNNNN.parquet`) and point the examples at it:

```sh
export ASENSE_DATA=/path/to/asense-dataset/data
```

Without `ASENSE_DATA`, the examples look for `../asense-dataset/data` next to this repo. The dataset's own README describes every column and the unit conversions; the examples apply those conversions in SQL so you can see them.

Two things about this device shape what the examples can show. It is a stationary reference unit, so its vibration records are mostly the sensor's own noise floor, while its tilt and temperature records are real. It also has no environmental sensor, so there are no noise readings to compute Lden or Lnight from; that example works on devices that have an `env` table.

Some packets were sent before the device clock was set, so their `time` lies in January 1970. Every example drops them with `time > 1.6e12`.

## Run

```sh
uv run examples/01_read_one_device.py
```

or, with your own environment, `pip install duckdb polars pyarrow` and `python examples/01_read_one_device.py`.

CI compiles every example on each push. It runs them against the data only when the repository variable `ASENSE_DATA_URL` points to a `.zip` of the export's `data` folder, because the dataset is not part of this repo.

## Examples

| File | Question |
|---|---|
| `01_read_one_device.py` | What does this device's export hold, and over which dates? |
| `02_resample_hourly.py` | How does raw vibration look hour by hour, and tilt day by day? |
| `03_peak_frequency.py` | At which frequencies does the device vibrate most, hour by hour? |
| `04_tilt_trend.py` | Is this sensor still tilting? (steps split off, temperature removed, 95 % interval) |
| `05_fft_spectrum.py` | What does the vibration spectrum look like, and which spectra hold spikes? |
| `06_lden_lnight.py` | How loud is it by day, evening and night? (needs an `env` table; stops cleanly without one) |

## Notebooks

`notebooks/` holds each example as a Jupyter notebook, with its question as the title. They are generated from the scripts, so edit the script and regenerate:

```sh
uv run --no-project --with nbformat python scripts/make_notebooks.py
uv run --no-project --with nbformat --with nbclient --with ipykernel --with duckdb --with polars --with pyarrow python scripts/run_notebooks.py
```

The second command runs every notebook and fails on the first cell that errors.

CI regenerates the notebooks and fails if they differ from the committed ones. It then runs all six on a small synthetic export (`scripts/make_fixture.py`: random numbers in the real layout, so it proves the code runs, not what the sensor shows), and on the real export too when `ASENSE_DATA_URL` is set.

`pyodide.json` records which notebooks run in the browser with Pyodide: 03 to 06 do, with the same output as CPython; 01 and 02 do not, because Polars in Pyodide cannot read Parquet. `scripts/check_pyodide.mjs` keeps that record true in CI.

## Licence

See `LICENSE`.
