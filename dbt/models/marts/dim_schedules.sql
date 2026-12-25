select
    schedules.schedule_key,
    schedules.agency,
    schedules.schedule_id,
    schedules.schedule_name,
    schedules.phase,
    phases.phase_group,
    schedules.completion_date,
    schedules.is_finished,
    schedules.last_report_id,
    schedules.in_latest_report
from {{ ref('int_schedules_now') }} as schedules
left join {{ ref('phases') }} as phases on schedules.phase = phases.phase
