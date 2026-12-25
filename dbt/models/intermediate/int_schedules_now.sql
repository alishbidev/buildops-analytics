-- The last known state of every schedule. The snapshot follows this table from report to report.
with latest as (
    select max(report_id) as report_id, max(report_date) as report_date from {{ ref('int_schedule_reports') }}
)

select
    schedules.schedule_key,
    schedules.agency,
    schedules.schedule_id,
    schedules.schedule_name,
    schedules.phase,
    schedules.completion_date,
    schedules.is_finished,
    schedules.report_id as last_report_id,
    schedules.report_id = latest.report_id as in_latest_report,
    cast(latest.report_date as timestamp) as as_of
from {{ ref('int_schedule_reports') }} as schedules
cross join latest
qualify row_number() over (partition by schedules.schedule_key order by schedules.report_id desc) = 1
