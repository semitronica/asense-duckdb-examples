"""Where the Parquet export lives, shared by every example."""
import glob
import os
from pathlib import Path

if os.environ.get("ASENSE_DATA"):
    DATA = Path(os.environ["ASENSE_DATA"])
else:  # next to this repo; looked up only here, so a shallow install path cannot break ASENSE_DATA runs
    DATA = Path(__file__).resolve().parents[2] / "asense-dataset" / "data"

# Packets sent before the device clock was set carry a 1970 time; drop them.
VALID_TIME = "time > 1.6e12"


def files(table: str) -> list[str]:
    """All Parquet files of one table, e.g. files("data")."""
    found = sorted(glob.glob(str(DATA / table / "*.parquet")))
    if not found:
        raise SystemExit(f"No Parquet files for table '{table}' under {DATA}. Set ASENSE_DATA to the export's data folder.")
    return found


def tables() -> list[str]:
    return sorted(p.name for p in DATA.iterdir() if p.is_dir() and any(p.glob("*.parquet")))
