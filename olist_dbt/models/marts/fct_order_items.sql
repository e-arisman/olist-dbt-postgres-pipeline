with order_items as (
    select * from {{ ref('stg_order_items') }}
),

orders as (
    select
        order_id,
        customer_id,
        order_status,
        purchased_at,
        delivered_at,
        estimated_delivery_at
    from {{ ref('stg_orders') }}
)

select
    oi.order_id || '-' || oi.order_item_id::text as order_item_key,
    oi.order_id,
    oi.order_item_id,
    o.customer_id,
    oi.product_id,
    oi.seller_id,
    o.purchased_at::date as purchase_date,
    o.order_status,
    o.purchased_at,
    o.delivered_at,
    o.estimated_delivery_at,
    oi.shipping_limit_at,
    oi.price,
    oi.freight_value,
    (oi.price + oi.freight_value)::numeric(10, 2) as total_item_value
from order_items oi
inner join orders o
    on oi.order_id = o.order_id