-- One row per schedule: the first completion date in the reports against the last one.
-- "First" means first published here. A project may have been late before May 2023.
with dated as (
    select
        *,
        row_number() over (partition by schedule_key order by report_id) as oldest,
        row_number() over (partition by schedule_key order by report_id desc) as newest
    from {{ ref('int_schedule_reports') }}
    where completion_date is not null
),

ends as (
    select
        schedule_key,
        max(agency) as agency,
        count(*) as reports_with_date,
        max(case when oldest = 1 then completion_date end) as first_completion_date,
        max(case when newest = 1 then completion_date end) as last_completion_date,
        max(case when newest = 1 and is_finished then 1 else 0 end) = 1 as is_finished
    from dated
    group by schedule_key
)

select
    *,
    {{ dbt.datediff('first_completion_date', 'last_completion_date', 'day') }} as days_moved,
    reports_with_date > 1 as is_comparable,
    case when reports_with_date > 1
        then {{ dbt.datediff('first_completion_date', 'last_completion_date', 'day') }} > 30 end as is_delayed
from ends
