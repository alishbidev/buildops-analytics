-- One budget per project and month. Where the city's history repeats a month with two different budgets,
-- the report of that month decides.
select
    history.project_key,
    history.month_id,
    history.budget_month,
    history.total_budget
from {{ ref('stg_budget_history') }} as history
left join {{ ref('int_project_reports') }} as reports
    on history.project_key = reports.project_key and history.month_id = reports.report_id
qualify row_number() over (
    partition by history.project_key, history.month_id
    order by case when history.total_budget = reports.total_budget then 0 else 1 end, history.total_budget
) = 1
