"""Execute every notebook in notebooks/ and fail on the first cell that errors.

    uv run --no-project --with nbformat --with nbclient --with ipykernel \\
        --with duckdb --with polars --with pyarrow python scripts/run_notebooks.py
"""
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
failed = 0
for path in sorted((ROOT / "notebooks").glob("*.ipynb")):
    nb = nbformat.read(path, as_version=4)
    try:
        NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(path.parent)}}).execute()
        print(f"ok    {path.name}")
    except Exception as e:  # noqa: BLE001 - report and keep going
        failed += 1
        print(f"FAIL  {path.name}: {str(e).splitlines()[-1] if str(e) else e}")
sys.exit(1 if failed else 0)
