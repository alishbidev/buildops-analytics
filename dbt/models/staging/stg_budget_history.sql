-- Still holds repeated rows for some projects. int_budget_points settles them.
select
    managing_agency || '-' || fms_id as project_key,
    year_month_reported as month_id,
    {{ month_start('year_month_reported') }} as budget_month,
    {{ to_dollars('total_budget') }} as total_budget
from {{ source('raw', 'budget_history') }}
