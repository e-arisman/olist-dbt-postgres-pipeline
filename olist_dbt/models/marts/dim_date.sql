with date_bounds as (
    select
        min(purchased_at)::date as min_date,
        max(purchased_at)::date as max_date
    from {{ ref('stg_orders') }}
    where purchased_at is not null
),

date_spine as (
    select
        generate_series(min_date, max_date, interval '1 day')::date as date_day
    from date_bounds
)

select
    date_day,
    extract(year from date_day)::integer as year,
    extract(quarter from date_day)::integer as quarter,
    extract(month from date_day)::integer as month,
    to_char(date_day, 'YYYY-MM') as year_month,
    trim(to_char(date_day, 'Month')) as month_name,
    extract(day from date_day)::integer as day_of_month,
    extract(isodow from date_day)::integer as day_of_week,
    trim(to_char(date_day, 'Day')) as day_name,
    case
        when extract(isodow from date_day) in (6, 7) then true
        else false
    end as is_weekend
from date_spine