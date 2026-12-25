-- One row per report, project and schedule. A project with several schedules repeats its budget here.
select
    managing_agency || '-' || fms_id as project_key,
    managing_agency || '-' || pid as schedule_key,
    reporting_period as report_id,
    {{ month_start('reporting_period') }} as report_date,
    managing_agency as agency,
    fms_id as project_id,
    pid as schedule_id,
    {{ to_dollars('total_budget') }} as total_budget,
    {{ to_dollars('spend_to_date') }} as spend_to_date,
    fms_project_name as project_name,
    agency_project_name as schedule_name,
    {{ clean_phase('current_phase') }} as phase,
    borough,
    ten_year_plan_category as category,
    _loaded_at
from {{ source('raw', 'project_reports') }}
