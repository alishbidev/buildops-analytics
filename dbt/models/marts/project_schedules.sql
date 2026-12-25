-- Which schedules belong to which projects. One project can have several, and one schedule can serve several.
select
    project_key || '/' || schedule_key as project_schedule_key,
    project_key,
    schedule_key,
    min(report_id) as first_report_id,
    max(report_id) as last_report_id
from {{ ref('stg_project_reports') }}
where schedule_key is not null
group by project_key, schedule_key
