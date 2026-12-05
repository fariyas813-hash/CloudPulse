"""Load raw cloud usage data from a CSV file."""

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "cloud_usage.csv"


def load_data(file_path: str | Path = RAW_DATA_PATH) -> pd.DataFrame:
    """Read a CSV and return its rows as a DataFrame."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Input CSV was not found: {path}")

    try:
        return pd.read_csv(path)
    except pd.errors.EmptyDataError as error:
        raise ValueError(f"Input CSV is empty: {path}") from error
    except (OSError, pd.errors.ParserError) as error:
        raise ValueError(f"Could not read CSV {path}: {error}") from error