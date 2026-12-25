-- One row per report and project. Safe to add up within one report.
select
    project_report_key,
    project_key,
    report_id,
    report_date,
    agency,
    total_budget,
    spend_to_date,
    total_budget - lag(total_budget) over (partition by project_key order by report_id) as budget_change
from {{ ref('int_project_reports') }}
