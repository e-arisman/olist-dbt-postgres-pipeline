with source as (
    select * from {{ source('olist_raw', 'order_payments') }}
),

cleaned as (
    select
        order_id,
        nullif(trim(payment_sequential), '')::integer as payment_sequential,
        lower(trim(payment_type)) as payment_type,
        nullif(trim(payment_installments), '')::integer as payment_installments,
        nullif(trim(payment_value), '')::numeric(10, 2) as payment_value
    from source
)

select * from cleaned