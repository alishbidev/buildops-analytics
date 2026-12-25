-- The project's budget must equal the sum of its yearly budgets, which the city publishes separately.
-- Both are rounded to whole dollars, so a few dollars of difference are allowed.
select reports.project_report_key, reports.total_budget, sum(years.year_budget) as yearly_total
from {{ ref('int_project_reports') }} as reports
inner join {{ ref('stg_budget_by_year') }} as years
    on reports.project_key = years.project_key and reports.report_id = years.report_id
group by reports.project_report_key, reports.total_budget
having abs(reports.total_budget - coalesce(sum(years.year_budget), 0)) > 20
