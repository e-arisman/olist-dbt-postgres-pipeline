-- Memastikan tidak ada item dengan harga negatif, ongkir negatif,
-- atau total nilai item <= 0 di tabel fakta.
select
    order_item_key,
    price,
    freight_value,
    total_item_value
from {{ ref('fct_order_items') }}
where price < 0
   or freight_value < 0
   or total_item_value <= 0