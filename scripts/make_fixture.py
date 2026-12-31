"""Write a small synthetic export so CI can run every example and notebook without the dataset.

The files follow the real export's layout (`<out>/<table>/part-00000.parquet`) and the columns
the examples read. The numbers are random: they check that the code runs, not what the real
sensor shows. Like ASENSE00000005 it has no `env` table.

    uv run --no-project --with numpy --with pyarrow python scripts/make_fixture.py fixture/data
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

ID = "ASENSE00000005"
T0 = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
HOUR = 3_600_000
DAYS = 100
rng = np.random.default_rng(5)


def write(out: Path, table: str, columns: dict) -> None:
    n = len(next(iter(columns.values())))
    columns = {"id": [ID] * n, **columns, "partition_type": [table] * n}
    (out / table).mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.table(columns), out / table / "part-00000.parquet", compression="snappy")


def hourly(out: Path) -> None:
    n = DAYS * 24
    t = T0 + np.arange(n) * HOUR
    temp = 15 + 8 * np.sin(np.arange(n) / 24 * 2 * np.pi / 30) + rng.normal(0, 0.3, n)
    step = np.where(np.arange(n) >= n // 2, 0.2, 0.0)  # a jump halfway, so example 04 finds two stretches
    theta = (0.5 + step + 0.001 * temp + rng.normal(0, 0.001, n)) * 2**24
    phi = (-0.3 + 0.0005 * temp + rng.normal(0, 0.001, n)) * 2**24
    peak = lambda: rng.integers(1, 200, n).astype(float)  # noqa: E731
    mag = lambda: rng.uniform(1, 500, n)  # noqa: E731
    cols = {
        "time": np.append(t, 1_000_000).tolist(),  # the last record has a 1970 time and must be dropped
        "odr": [50] * (n + 1),
        "scale": [4.0] * (n + 1),
        "theta": np.append(theta, 0).tolist(),
        "phi": np.append(phi, 0).tolist(),
        "tamb": np.append(temp, 0).tolist(),
    }
    for axis in "xyz":
        for k in (1, 2):
            cols[f"n{axis}{k}"] = np.append(peak(), 0).tolist()
            cols[f"m{axis}{k}"] = np.append(mag(), 0).tolist()
    write(out, "data", cols)


def acc(out: Path) -> None:
    n = 72  # three days of hourly packets
    t = T0 + np.arange(n) * HOUR
    cols = {
        "time": t.tolist(),
        "scale": [4.0] * n,
        "odr": [50] * n,
        "axyz": [rng.normal(0, 40, 192).round().tolist() for _ in range(n)],
        "tamb": rng.normal(15, 1, n).tolist(),
    }
    write(out, "acc", cols)


def fft(out: Path) -> None:
    n = 6  # two records per axis
    spectra = [np.abs(rng.normal(0, 20, 201)) for _ in range(n)]
    spectra[1][57] = 40_000  # one spike, as the real export has
    cols = {
        "time": (T0 + np.arange(n) * HOUR).tolist(),
        "axis": [i % 3 for i in range(n)],
        "scale": [4.0] * n,
        "odr": [50] * n,
        "fft": [s.tolist() for s in spectra],
    }
    write(out, "fft", cols)


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "fixture/data")
    hourly(target)
    acc(target)
    fft(target)
    print(f"wrote {target}")
