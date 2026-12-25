-- One row per project: its first budget in the reports, and its last. Projects that later left the reports
-- are included. The city's own history table goes back further, but leaves most of those out.
with ends as (
    select
        project_key,
        max(agency) as agency,
        count(*) as reports,
        min(report_id) as first_report_id,
        max(report_id) as last_report_id
    from {{ ref('int_project_reports') }}
    group by project_key
),

oldest as (
    select project_key, budget_month, total_budget
    from {{ ref('int_budget_points') }}
    qualify row_number() over (partition by project_key order by month_id) = 1
)

select
    ends.project_key,
    ends.agency,
    ends.reports,
    ends.first_report_id,
    ends.last_report_id,
    first_report.total_budget as first_budget,
    last_report.total_budget as last_budget,
    last_report.total_budget - first_report.total_budget as budget_growth,
    ends.reports > 1 and first_report.total_budget > 0 as is_comparable,
    case when ends.reports > 1 and first_report.total_budget > 0
        then last_report.total_budget > first_report.total_budget * 1.1 end as grew_over_10_percent,
    oldest.budget_month as oldest_known_month,
    oldest.total_budget as oldest_known_budget
from ends
inner join {{ ref('int_project_reports') }} as first_report
    on ends.project_key = first_report.project_key and ends.first_report_id = first_report.report_id
inner join {{ ref('int_project_reports') }} as last_report
    on ends.project_key = last_report.project_key and ends.last_report_id = last_report.report_id
left join oldest on ends.project_key = oldest.project_key
