{% snapshot snap_schedules %}
{{ config(
    unique_key='schedule_key',
    strategy='check',
    check_cols=['phase', 'completion_date', 'is_finished', 'in_latest_report'],
    updated_at='as_of'
) }}
-- Versions are dated by the report they came from, not by the day the pipeline ran.
select schedule_key, phase, completion_date, is_finished, in_latest_report, as_of
from {{ ref('int_schedules_now') }}
{% endsnapshot %}
