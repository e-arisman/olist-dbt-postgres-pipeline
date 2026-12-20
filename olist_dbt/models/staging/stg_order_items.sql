with source as (
    select * from {{ source('olist_raw', 'order_items') }}
),

cleaned as (
    select
        order_id,
        nullif(trim(order_item_id), '')::integer as order_item_id,
        product_id,
        seller_id,
        nullif(trim(shipping_limit_date), '')::timestamp as shipping_limit_at,
        nullif(trim(price), '')::numeric(10, 2) as price,
        nullif(trim(freight_value), '')::numeric(10, 2) as freight_value
    from source
)

select * from cleaned