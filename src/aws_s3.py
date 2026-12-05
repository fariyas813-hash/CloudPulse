"""Optional, explicitly invoked uploads to an AWS S3 bucket."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def upload_file_to_s3(
    file_path: str | Path,
    bucket_name: str | None = None,
    object_key: str | None = None,
) -> tuple[bool, str]:
    """Upload one file using credentials loaded from the environment."""
    bucket = bucket_name or os.getenv("AWS_S3_BUCKET")
    if not bucket:
        return False, "S3 upload skipped: set AWS_S3_BUCKET to enable uploads."

    path = Path(file_path)
    if not path.is_file():
        return False, f"S3 upload skipped: file does not exist: {path}"

    access_key_id = os.getenv("AWS_ACCESS_KEY_ID")
    secret_access_key = os.getenv("AWS_SECRET_ACCESS_KEY")
    if not access_key_id or not secret_access_key:
        return (
            False,
            "S3 upload skipped: set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY "
            "to enable uploads.",
        )

    try:
        import boto3

        boto3.client(
            "s3",
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            region_name=os.getenv("AWS_DEFAULT_REGION"),
        ).upload_file(str(path), bucket, object_key or path.name)
        return True, f"Uploaded {path.name} to s3://{bucket}/{object_key or path.name}"
    except ImportError:
        return False, "S3 upload unavailable: install boto3 with 'pip install boto3'."
    except Exception as error:
        return False, f"S3 upload failed: {error}"


def upload_raw_csv_to_s3(bucket_name: str | None = None) -> tuple[bool, str]:
    """Upload the raw CSV when this function is explicitly called."""
    project_root = Path(__file__).resolve().parents[1]
    path = project_root / "data" / "raw" / "cloud_usage.csv"
    return upload_file_to_s3(path, bucket_name, "raw/cloud_usage.csv")


def upload_processed_csv_to_s3(bucket_name: str | None = None) -> tuple[bool, str]:
    """Upload the processed CSV when this function is explicitly called."""
    project_root = Path(__file__).resolve().parents[1]
    path = project_root / "data" / "processed" / "cleaned_cloud_usage.csv"
    return upload_file_to_s3(path, bucket_name, "processed/cleaned_cloud_usage.csv")