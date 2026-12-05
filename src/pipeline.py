"""Coordinate the extract, transform, validate, analyze, and load steps."""

import logging
from pathlib import Path

import pandas as pd

from src.cleaning import PROCESSED_DATA_PATH, clean_data
from src.cost_analysis import analyze_costs
from src.ingestion import RAW_DATA_PATH, load_data
from src.quality_check import check_data_quality

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOG_PATH = PROJECT_ROOT / "logs" / "cloudpulse.log"


def _configure_logging() -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler()],
        force=True,
    )


def run_pipeline(
    input_path: str | Path = RAW_DATA_PATH,
    output_path: str | Path = PROCESSED_DATA_PATH,
) -> dict[str, object]:
    """Run the ETL workflow and return its data, report, and analysis results."""
    _configure_logging()
    logger = logging.getLogger(__name__)
    try:
        logger.info("Pipeline started")
        raw_data = load_data(input_path)
        quality_report = check_data_quality(raw_data)
        logger.info("Extracted %s raw records", len(raw_data))

        cleaned_data = clean_data(raw_data, output_path)
        logger.info("Transformed and loaded %s cleaned records", len(cleaned_data))

        analysis = analyze_costs(cleaned_data)
        logger.info("Validation score: %s/100", quality_report["quality_score"])
        logger.info("Pipeline completed successfully")
        return {
            "data": cleaned_data,
            "quality_report": quality_report,
            "analysis": analysis,
            "output_path": str(output_path),
        }
    except Exception:
        logger.exception("Pipeline failed")
        raise