-- The history recorded by the snapshot must agree with the history the city publishes, report by report.
-- Reports the city corrected later are left out: the snapshot keeps what was published at the time.
select reports.schedule_report_key, reports.completion_date, versions.completion_date as recorded_date
from {{ ref('int_schedule_reports') }} as reports
inner join {{ ref('snap_schedules') }} as versions
    on reports.schedule_key = versions.schedule_key
    and cast(reports.report_date as timestamp) >= versions.dbt_valid_from
    and (cast(reports.report_date as timestamp) < versions.dbt_valid_to or versions.dbt_valid_to is null)
where reports.report_id not in (
        select release_id from {{ source('raw', 'loads') }}
        where table_name = 'schedule_history' and revisions > 0
    )
    and (
        reports.completion_date is distinct from versions.completion_date
        or reports.phase is distinct from versions.phase
    )
