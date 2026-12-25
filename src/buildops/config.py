"""The four published tables, and where things are kept."""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
DATABASE = ROOT / "data" / "warehouse" / "buildops.duckdb"
DBT = ROOT / "dbt"
SITE = "https://data.cityofnewyork.us"


@dataclass(frozen=True)
class Table:
    name: str
    source_id: str
    period: str  # the column that says which report or month a row belongs to
    columns: tuple[str, ...]


TABLES = (
    Table("project_reports", "fb86-vt7u", "reporting_period", (
        "reporting_period", "managing_agency", "sponsor_agency", "pid", "fms_id", "total_budget", "spend_to_date",
        "spend_to_date_1", "fms_project_name", "agency_project_name", "agency_project_description", "current_phase",
        "current_phase_start", "forecast_current_phase_end", "forecast_completion", "actual_design_start",
        "actual_design_end", "actual_construction", "actual_construction_1", "actual_construction_start",
        "actual_construction_end", "borough", "community_board", "budget_line", "ten_year_plan_category",
        "agency_data_date", "fms_data_date")),
    Table("budget_by_year", "gyhf-rsr3", "reporting_period", (
        "reporting_period", "managing_agency", "fms_id", "fiscal_year", "total_budget_city_non_city", "city",
        "non_city", "spend")),
    Table("schedule_history", "95tx-snak", "reporting_period", (
        "reporting_period", "managing_agency", "pid", "agency_project_name", "current_phase", "completion_date",
        "completion_date_type", "variance_day", "reason_for_forecast_completion_change", "data_date")),
    Table("budget_history", "qj5n-h5qp", "year_month_reported", (
        "managing_agency", "fms_id", "year_month_reported", "total_budget", "spend_to_date", "spend_to_date_1",
        "budget_variance", "budget_variance_1")),
)
