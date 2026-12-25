-- One row for each time a completion date moved between two reports next to each other.
with compared as (
    select
        *,
        lag(completion_date) over (partition by schedule_key order by report_id) as previous_date
    from {{ ref('int_schedule_reports') }}
)

select
    schedule_report_key,
    schedule_key,
    report_id,
    report_date,
    agency,
    previous_date,
    completion_date,
    {{ dbt.datediff('previous_date', 'completion_date', 'day') }} as days_moved,
    reason
from compared
where completion_date <> previous_date
