"""Find common data issues and summarize the input quality."""

import pandas as pd


def check_data_quality(data: pd.DataFrame) -> dict[str, object]:
    """Return issue counts and a 0-100 quality score for the supplied rows."""
    row_count = len(data)
    cell_count = max(1, data.shape[0] * data.shape[1])
    missing_values = int(data.isna().sum().sum())
    duplicate_rows = int(data.duplicated().sum())

    costs = pd.to_numeric(data.get("cost_usd", pd.Series(dtype=float)), errors="coerce")
    negative_cost_rows = int((costs < 0).sum())

    if "date" in data:
        dates = pd.to_datetime(data["date"], errors="coerce")
        invalid_date_rows = int(dates.isna().sum())
    else:
        invalid_date_rows = row_count

    missing_rate = missing_values / cell_count
    row_denominator = max(row_count, 1)
    issue_rate = (
        0.4 * missing_rate
        + 0.2 * duplicate_rows / row_denominator
        + 0.2 * negative_cost_rows / row_denominator
        + 0.2 * invalid_date_rows / row_denominator
    )
    score = round(max(0.0, 100.0 * (1.0 - issue_rate)), 2)

    return {
        "row_count": row_count,
        "missing_values": missing_values,
        "duplicate_rows": duplicate_rows,
        "negative_cost_rows": negative_cost_rows,
        "invalid_date_rows": invalid_date_rows,
        "quality_score": score,
        "status": "Good" if score >= 90 else "Needs attention",
    }