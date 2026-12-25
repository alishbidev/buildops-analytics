-- One row per agency. Budget and project count are from the latest report; growth and delay cover all reports.
with current_budget as (
    select agency, count(*) as current_projects, sum(total_budget) as current_budget, sum(spend_to_date) as spend
    from {{ ref('fct_project_budgets') }}
    where report_id = (select max(report_id) from {{ ref('fct_project_budgets') }})
    group by agency
),

growth as (
    select
        agency,
        count(case when is_comparable then 1 end) as projects_compared,
        count(case when grew_over_10_percent then 1 end) as projects_grew,
        sum(case when is_comparable then first_budget end) as first_budget,
        sum(case when is_comparable then last_budget end) as last_budget
    from {{ ref('fct_budget_growth') }}
    group by agency
),

delays as (
    select
        agency,
        count(case when is_comparable then 1 end) as schedules_compared,
        count(case when is_delayed then 1 end) as schedules_delayed,
        median(case when is_delayed then days_moved end) as median_days_when_delayed
    from {{ ref('fct_schedule_delays') }}
    group by agency
)

select
    growth.agency,
    coalesce(current_budget.current_projects, 0) as current_projects,
    coalesce(current_budget.current_budget, 0) as current_budget,
    coalesce(current_budget.spend, 0) as spend_to_date,
    growth.projects_compared,
    growth.projects_grew,
    growth.first_budget,
    growth.last_budget,
    coalesce(delays.schedules_compared, 0) as schedules_compared,
    coalesce(delays.schedules_delayed, 0) as schedules_delayed,
    delays.median_days_when_delayed
from growth
left join current_budget on growth.agency = current_budget.agency
left join delays on growth.agency = delays.agency
