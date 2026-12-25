-- One row per report and schedule. A date the city can't mean (year 3026) is emptied and flagged, not guessed.
with typed as (
    select
        *,
        {{ to_day('completion_date') }} as published_completion_date
    from {{ source('raw', 'schedule_history') }}
)

select
    managing_agency || '-' || pid as schedule_key,
    reporting_period as report_id,
    {{ month_start('reporting_period') }} as report_date,
    managing_agency as agency,
    pid as schedule_id,
    agency_project_name as schedule_name,
    {{ clean_phase('current_phase') }} as phase,
    case when published_completion_date between date '1990-01-01' and date '2100-12-31'
        then published_completion_date end as completion_date,
    coalesce(published_completion_date not between date '1990-01-01' and date '2100-12-31', false)
        as is_impossible_date,
    completion_date_type,
    try_cast(variance_day as integer) as published_days_moved,
    reason_for_forecast_completion_change as published_reason,
    _loaded_at
from typed
