{{ config(materialized='incremental', incremental_strategy='delete+insert', unique_key='report_id') }}
-- One row per report and project, so each budget counts once however many schedules the project has.
-- A report that arrives or changes is rebuilt whole; the others are left alone.
select
    report_id || '-' || project_key as project_report_key,
    project_key,
    report_id,
    report_date,
    max(agency) as agency,
    max(project_id) as project_id,
    max(project_name) as project_name,
    max(borough) as borough,
    max(category) as category,
    max(total_budget) as total_budget,
    max(spend_to_date) as spend_to_date,
    count(schedule_key) as schedule_count,
    count(*) as published_rows,
    max(_loaded_at) as _loaded_at
from {{ ref('stg_project_reports') }}
{% if is_incremental() %}
where _loaded_at > (select max(_loaded_at) from {{ this }})
{% endif %}
group by project_key, report_id, report_date
