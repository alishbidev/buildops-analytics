-- Every published project of every report must reach the marts, exactly once.
with published as (
    select reporting_period as report_id, count(distinct managing_agency || '-' || fms_id) as projects
    from {{ source('raw', 'project_reports') }}
    group by reporting_period
),

built as (
    select report_id, count(*) as projects from {{ ref('fct_project_budgets') }} group by report_id
)

select published.report_id, published.projects, built.projects as built_projects
from published
full outer join built on published.report_id = built.report_id
where published.projects is distinct from built.projects
