"""Create repeatable synthetic cloud usage records for the demo pipeline."""

from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "cloud_usage.csv"


def generate_sample_data(
    output_path: str | Path = RAW_DATA_PATH,
    records: int = 560,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate synthetic AWS usage data with known quality issues and spikes."""
    if records < 500:
        raise ValueError("records must be at least 500")

    random = np.random.default_rng(seed)
    dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=56)
    services = ["Amazon EC2", "Amazon S3", "Amazon RDS", "AWS Lambda", "Amazon Athena"]
    regions = ["us-east-1", "us-west-2", "eu-west-1", "ap-southeast-1"]
    pipelines = ["daily_ingestion", "billing_summary", "customer_events", "usage_rollup"]
    statuses = ["Success", "Failed", "Running"]

    data = pd.DataFrame(
        {
            "date": random.choice(dates, size=records),
            "service": random.choice(services, size=records, p=[0.35, 0.24, 0.18, 0.14, 0.09]),
            "region": random.choice(regions, size=records),
            "usage_amount": random.lognormal(mean=2.2, sigma=0.8, size=records).round(2),
            "cost_usd": random.lognormal(mean=2.7, sigma=0.7, size=records).round(2),
            "pipeline_name": random.choice(pipelines, size=records),
            "pipeline_status": random.choice(statuses, size=records, p=[0.82, 0.13, 0.05]),
        }
    )

    # Add a few large but plausible charges so the rule-based alert has examples.
    spike_indexes = random.choice(data.index, size=max(5, records // 50), replace=False)
    data.loc[spike_indexes, "cost_usd"] *= 12

    # Deliberately introduce missing values and exact duplicate rows for validation.
    for column, row_indexes in {
        "service": [3, 29],
        "region": [11],
        "usage_amount": [7, 101],
        "cost_usd": [18, 207],
        "pipeline_status": [23],
    }.items():
        data.loc[row_indexes, column] = np.nan

    duplicates = data.sample(n=5, random_state=seed)
    data = pd.concat([data, duplicates], ignore_index=True)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(output, index=False)
    return data


if __name__ == "__main__":
    generated = generate_sample_data()
    print(f"Generated {len(generated)} records at {RAW_DATA_PATH}")