-- One row per project, as it stood in the last report that listed it.
with ranked as (
    select
        *,
        min(report_id) over (partition by project_key) as first_report_id,
        row_number() over (partition by project_key order by report_id desc) as newest
    from {{ ref('int_project_reports') }}
)

select
    project_key,
    agency,
    project_id,
    project_name,
    borough,
    category,
    first_report_id,
    report_id as last_report_id,
    report_id = (select max(report_id) from {{ ref('int_project_reports') }}) as in_latest_report,
    schedule_count
from ranked
where newest = 1
