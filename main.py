"""Command-line entry point for the CloudPulse ETL pipeline."""

import os

from dotenv import load_dotenv

from src.aws_s3 import upload_processed_csv_to_s3, upload_raw_csv_to_s3
from src.data_generator import RAW_DATA_PATH, generate_sample_data
from src.pipeline import run_pipeline


def main() -> None:
    """Create demo input data when needed, then run the ETL pipeline."""
    load_dotenv()
    if not RAW_DATA_PATH.exists():
        print("No raw CSV found; generating sample data first.")
        generate_sample_data()

    result = run_pipeline()
    report = result["quality_report"]
    analysis = result["analysis"]
    print(f"Pipeline finished. Cleaned data: {result['output_path']}")
    print(f"Raw data quality: {report['quality_score']}/100 ({report['status']})")
    print(f"Total cloud cost: ${analysis['total_cost_usd']:,.2f}")
    bucket = os.getenv("AWS_S3_BUCKET")
    for _, message in (
        upload_raw_csv_to_s3(bucket),
        upload_processed_csv_to_s3(bucket),
    ):
        print(message)


if __name__ == "__main__":
    main()