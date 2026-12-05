"""Clean raw records and save a consistent CSV for analysis."""

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_cloud_usage.csv"
REQUIRED_COLUMNS = [
    "date",
    "service",
    "region",
    "usage_amount",
    "cost_usd",
    "pipeline_name",
    "pipeline_status",
]


def clean_data(
    data: pd.DataFrame,
    output_path: str | Path = PROCESSED_DATA_PATH,
) -> pd.DataFrame:
    """Remove duplicates, repair missing values, standardize types, and save."""
    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(data.columns))
    if missing_columns:
        raise ValueError(f"Input is missing required columns: {', '.join(missing_columns)}")

    cleaned = data[REQUIRED_COLUMNS].copy().drop_duplicates().reset_index(drop=True)
    cleaned["date"] = pd.to_datetime(cleaned["date"], errors="coerce")
    cleaned = cleaned.dropna(subset=["date"]).copy()

    for column in ["service", "region", "pipeline_name", "pipeline_status"]:
        cleaned[column] = cleaned[column].fillna("Unknown").astype("string").str.strip()

    for column in ["usage_amount", "cost_usd"]:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")
        median_value = cleaned[column].median()
        cleaned[column] = cleaned[column].fillna(0 if pd.isna(median_value) else median_value)

    cleaned["usage_amount"] = cleaned["usage_amount"].astype(float)
    cleaned["cost_usd"] = cleaned["cost_usd"].astype(float)
    cleaned["date"] = cleaned["date"].dt.strftime("%Y-%m-%d")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(output, index=False)
    return cleaned