SELECT 'customers' AS tbl, md5(string_agg(t::text, E'\n' ORDER BY customer_id)) AS digest FROM customers t
UNION ALL
SELECT 'products', md5(string_agg(t::text, E'\n' ORDER BY product_id)) FROM products t
UNION ALL
SELECT 'orders', md5(string_agg(t::text, E'\n' ORDER BY order_id)) FROM orders t
UNION ALL
SELECT 'order_items', md5(string_agg(t::text, E'\n' ORDER BY order_id, product_id)) FROM order_items t
ORDER BY 1;
