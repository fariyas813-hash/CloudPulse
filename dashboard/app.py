"""Streamlit dashboard for exploring CloudPulse pipeline and cost results."""

import sys
import tempfile
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.cleaning import clean_data
from src.cost_analysis import analyze_costs
from src.ingestion import RAW_DATA_PATH, load_data
from src.pipeline import run_pipeline
from src.quality_check import check_data_quality

PROCESSED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_cloud_usage.csv"

st.set_page_config(page_title="CloudPulse | Cloud Operations", page_icon="☁", layout="wide")
st.title("CloudPulse")
st.caption("Cloud cost visibility and data pipeline health, in one place.")

with st.sidebar:
    st.header("Controls")
    uploaded_file = st.file_uploader("Upload custom cloud usage CSV", type=["csv"])
    if st.button("Refresh dashboard", use_container_width=True):
        st.rerun()
    if st.button("Run ETL pipeline", type="primary", use_container_width=True):
        try:
            if not RAW_DATA_PATH.exists():
                from src.data_generator import generate_sample_data

                generate_sample_data()
            with st.spinner("Running the CloudPulse ETL pipeline..."):
                run_pipeline()
            st.success("Pipeline completed. Dashboard data is refreshed.")
            st.rerun()
        except Exception as error:
            st.error(f"Pipeline failed: {error}")

quality = None
if uploaded_file is not None:
    try:
        uploaded_data = pd.read_csv(uploaded_file)
    except (OSError, ValueError, pd.errors.ParserError) as error:
        st.error(f"Could not read uploaded CSV: {error}")
        st.stop()

    required_upload_columns = {"date", "service_name", "cost_usd", "pipeline_status"}
    missing_columns = sorted(required_upload_columns - set(uploaded_data.columns))
    if missing_columns:
        st.warning(
            "The uploaded CSV is missing required columns: "
            f"{', '.join(missing_columns)}."
        )
        st.stop()

    quality = check_data_quality(uploaded_data)
    cleaning_input = uploaded_data.drop(columns=["service"], errors="ignore").rename(
        columns={"service_name": "service"}
    )
    for column, default in {
        "region": "Unknown",
        "usage_amount": 0,
        "pipeline_name": "Uploaded CSV",
    }.items():
        if column not in cleaning_input:
            cleaning_input[column] = default

    try:
        with tempfile.TemporaryDirectory() as temporary_directory:
            data = clean_data(
                cleaning_input,
                Path(temporary_directory) / "cleaned_upload.csv",
            )
    except (OSError, ValueError) as error:
        st.error(f"Could not process uploaded CSV: {error}")
        st.stop()
    if data.empty:
        st.warning("The uploaded CSV contains no rows with valid dates to display.")
        st.stop()
else:
    if not PROCESSED_DATA_PATH.exists():
        st.info("No processed data found yet. Select **Run ETL pipeline** to create sample data and populate the dashboard.")
        st.stop()

    try:
        data = pd.read_csv(PROCESSED_DATA_PATH)
        if "date" not in data or data.empty:
            st.error("The processed CSV is empty or does not include a date column. Run the ETL pipeline again.")
            st.stop()
        data["date"] = pd.to_datetime(data["date"], errors="coerce")
        data = data.dropna(subset=["date"])
    except (OSError, ValueError, pd.errors.ParserError) as error:
        st.error(f"Could not load processed data: {error}")
        st.stop()

with st.sidebar:
    services = sorted(data["service"].dropna().astype(str).unique())
    selected_services = st.multiselect("Services", services, default=services)
    statuses = sorted(data["pipeline_status"].dropna().astype(str).unique())
    selected_statuses = st.multiselect("Pipeline status", statuses, default=statuses)
    min_date = data["date"].min().date()
    max_date = data["date"].max().date()
    selected_dates = st.date_input("Date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)

filtered_data = data[
    data["service"].astype(str).isin(selected_services)
    & data["pipeline_status"].astype(str).isin(selected_statuses)
].copy()
if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
    start_date, end_date = selected_dates
    filtered_data = filtered_data[
        filtered_data["date"].dt.date.between(start_date, end_date)
    ]

analysis = analyze_costs(filtered_data) if not filtered_data.empty else {
    "total_cost_usd": 0.0,
    "service_cost": pd.DataFrame(columns=["service", "cost_usd"]),
    "daily_cost": pd.DataFrame(columns=["date", "cost_usd"]),
    "most_expensive_service": "N/A",
    "cost_spikes": pd.DataFrame(columns=["date", "cost_usd"]),
    "spike_threshold_usd": 0.0,
    "pipeline_status_counts": {},
    "recommendations": ["Choose at least one service and pipeline status to view recommendations."],
}

if quality is None:
    try:
        quality_source = load_data(RAW_DATA_PATH) if RAW_DATA_PATH.exists() else data
        quality = check_data_quality(quality_source)
    except (OSError, ValueError):
        quality = check_data_quality(data)

status_counts = analysis["pipeline_status_counts"]
success_count = sum(count for status, count in status_counts.items() if str(status).lower() == "success")
failed_count = sum(count for status, count in status_counts.items() if str(status).lower() == "failed")

metric_columns = st.columns(4)
metric_columns[0].metric("Total cloud cost", f"${analysis['total_cost_usd']:,.2f}")
metric_columns[1].metric("Records in view", f"{len(filtered_data):,}")
metric_columns[2].metric("Data quality score", f"{quality['quality_score']:.1f}/100")
metric_columns[3].metric("Successful / failed runs", f"{success_count:,} / {failed_count:,}")

st.divider()
chart_left, chart_right = st.columns(2)
with chart_left:
    st.subheader("Daily cloud cost")
    if not analysis["daily_cost"].empty:
        figure = px.line(analysis["daily_cost"], x="date", y="cost_usd", markers=True,
                         labels={"date": "Date", "cost_usd": "Cost (USD)"})
        figure.update_layout(margin=dict(l=0, r=0, t=10, b=0), hovermode="x unified")
        st.plotly_chart(figure, use_container_width=True)
    else:
        st.info("No cost records match these filters.")
with chart_right:
    st.subheader("Cost by service")
    if not analysis["service_cost"].empty:
        figure = px.bar(analysis["service_cost"], x="service", y="cost_usd", color="service",
                        labels={"service": "AWS service", "cost_usd": "Cost (USD)"})
        figure.update_layout(showlegend=False, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(figure, use_container_width=True)
    else:
        st.info("No service costs match these filters.")

lower_left, lower_right = st.columns(2)
with lower_left:
    st.subheader("Pipeline run status")
    if status_counts:
        status_data = pd.DataFrame(status_counts.items(), columns=["status", "runs"])
        figure = px.bar(status_data, x="status", y="runs", color="status",
                        labels={"status": "Status", "runs": "Records"})
        figure.update_layout(showlegend=False, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(figure, use_container_width=True)
    else:
        st.info("No pipeline runs match these filters.")
with lower_right:
    st.subheader("Cost anomaly alerts")
    spikes = analysis["cost_spikes"]
    if spikes.empty:
        st.success("No daily cost spikes detected for this selection.")
    else:
        for row in spikes.itertuples(index=False):
            st.warning(f"{pd.Timestamp(row.date).date()}: ${row.cost_usd:,.2f} (threshold ${analysis['spike_threshold_usd']:,.2f})")

st.subheader("Cost optimization recommendations")
for recommendation in analysis["recommendations"]:
    st.markdown(f"- {recommendation}")

with st.expander("Data quality details"):
    st.write(f"Raw records checked: {quality['row_count']:,}")
    st.write(f"Missing values: {quality['missing_values']:,} · Duplicate rows: {quality['duplicate_rows']:,} · Negative costs: {quality['negative_cost_rows']:,} · Invalid dates: {quality['invalid_date_rows']:,}")

st.subheader("Usage records")
st.dataframe(filtered_data.sort_values("date", ascending=False), use_container_width=True, hide_index=True)