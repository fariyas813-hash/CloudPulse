"""Summarize cloud charges and produce simple rule-based alerts."""

import pandas as pd


def analyze_costs(data: pd.DataFrame) -> dict[str, object]:
    """Calculate costs, service rankings, daily totals, alerts, and suggestions."""
    required = {"date", "service", "cost_usd", "pipeline_name", "pipeline_status"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Cannot analyze data; missing columns: {', '.join(sorted(missing))}")

    frame = data.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame["cost_usd"] = pd.to_numeric(frame["cost_usd"], errors="coerce").fillna(0)
    frame = frame.dropna(subset=["date"])

    service_cost = frame.groupby("service", dropna=False)["cost_usd"].sum().sort_values(ascending=False)
    daily_cost = frame.groupby("date")["cost_usd"].sum().sort_index()
    typical_daily_cost = float(daily_cost.median()) if not daily_cost.empty else 0.0
    spike_threshold = typical_daily_cost * 1.8
    spikes = daily_cost[daily_cost > spike_threshold] if typical_daily_cost > 0 else daily_cost.iloc[0:0]

    recommendations = []
    if not service_cost.empty:
        highest_service = str(service_cost.index[0])
        share = float(service_cost.iloc[0] / max(service_cost.sum(), 1) * 100)
        recommendations.append(
            f"Review {highest_service}: it accounts for {share:.1f}% of recorded spend."
        )
    if not spikes.empty:
        recommendations.append(
            f"Investigate {len(spikes)} high-spend day(s); each exceeded 1.8x the median daily cost."
        )
    if (frame["pipeline_status"].astype("string").str.lower() == "failed").any():
        recommendations.append("Review failed pipeline runs to prevent retries from increasing cloud costs.")
    if not recommendations:
        recommendations.append("No immediate cost actions were found; continue monitoring daily spend.")

    status_counts = frame["pipeline_status"].fillna("Unknown").value_counts().to_dict()
    return {
        "total_cost_usd": round(float(frame["cost_usd"].sum()), 2),
        "service_cost": service_cost.rename_axis("service").reset_index(name="cost_usd"),
        "daily_cost": daily_cost.rename_axis("date").reset_index(name="cost_usd"),
        "most_expensive_service": str(service_cost.index[0]) if not service_cost.empty else "N/A",
        "cost_spikes": spikes.rename_axis("date").reset_index(name="cost_usd"),
        "spike_threshold_usd": round(spike_threshold, 2),
        "pipeline_status_counts": status_counts,
        "recommendations": recommendations,
    }