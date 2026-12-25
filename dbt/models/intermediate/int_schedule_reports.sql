{{ config(materialized='incremental', incremental_strategy='delete+insert', unique_key='report_id') }}
-- One row per report and schedule, with the reason in short words.
select
    history.report_id || '-' || history.schedule_key as schedule_report_key,
    history.schedule_key,
    history.report_id,
    history.report_date,
    history.agency,
    history.schedule_id,
    history.schedule_name,
    history.phase,
    history.completion_date,
    history.is_impossible_date,
    history.completion_date_type = 'Actual' as is_finished,
    history.published_days_moved,
    case when history.published_reason is not null then coalesce(reasons.reason, 'Not mapped') end as reason,
    history._loaded_at
from {{ ref('stg_schedule_history') }} as history
left join {{ ref('delay_reasons') }} as reasons on history.published_reason = reasons.published_reason
{% if is_incremental() %}
where history._loaded_at > (select max(_loaded_at) from {{ this }})
{% endif %}
