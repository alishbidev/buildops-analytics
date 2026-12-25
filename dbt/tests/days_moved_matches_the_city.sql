-- The city publishes its own number of days. Ours must agree wherever neither date is impossible.
select changes.schedule_report_key, changes.days_moved, reports.published_days_moved
from {{ ref('fct_schedule_changes') }} as changes
inner join {{ ref('int_schedule_reports') }} as reports
    on changes.schedule_report_key = reports.schedule_report_key
where changes.days_moved <> reports.published_days_moved
