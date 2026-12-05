"""Focused tests for the CloudPulse data pipeline building blocks."""

import pandas as pd

from src.cleaning import clean_data
from src.cost_analysis import analyze_costs
from src.ingestion import load_data
from src.quality_check import check_data_quality


def sample_data() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "date": ["2026-01-01", "2026-01-02", "2026-01-02"],
            "service": ["Amazon S3", "Amazon EC2", "Amazon EC2"],
            "region": ["us-east-1", "us-east-1", "us-east-1"],
            "usage_amount": [10, 20, 20],
            "cost_usd": [5.0, 7.0, 7.0],
            "pipeline_name": ["ingestion", "billing", "billing"],
            "pipeline_status": ["Success", "Failed", "Failed"],
        }
    )


def test_csv_ingestion_reads_rows(tmp_path):
    csv_path = tmp_path / "usage.csv"
    sample_data().to_csv(csv_path, index=False)

    loaded = load_data(csv_path)

    assert len(loaded) == 3
    assert loaded.loc[0, "service"] == "Amazon S3"


def test_cleaning_removes_duplicates_and_fills_missing_values(tmp_path):
    data = sample_data()
    data.loc[0, "region"] = None
    output_path = tmp_path / "cleaned.csv"

    cleaned = clean_data(data, output_path)

    assert len(cleaned) == 2
    assert cleaned["region"].isna().sum() == 0
    assert output_path.is_file()


def test_duplicate_removal_keeps_one_copy(tmp_path):
    data = pd.concat([sample_data().iloc[[0]], sample_data().iloc[[0]]], ignore_index=True)

    cleaned = clean_data(data, tmp_path / "cleaned.csv")

    assert len(cleaned) == 1


def test_quality_report_detects_negative_cost():
    data = sample_data()
    data.loc[0, "cost_usd"] = -5

    report = check_data_quality(data)

    assert report["negative_cost_rows"] == 1
    assert report["quality_score"] < 100


def test_cost_analysis_calculates_total_and_highest_service():
    analysis = analyze_costs(sample_data().drop_duplicates())

    assert analysis["total_cost_usd"] == 12.0
    assert analysis["most_expensive_service"] == "Amazon EC2"
    assert not analysis["daily_cost"].empty