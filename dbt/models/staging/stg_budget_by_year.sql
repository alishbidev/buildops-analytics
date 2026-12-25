select
    managing_agency || '-' || fms_id as project_key,
    reporting_period as report_id,
    try_cast(fiscal_year as integer) as fiscal_year,
    {{ to_dollars('total_budget_city_non_city') }} as year_budget
from {{ source('raw', 'budget_by_year') }}
