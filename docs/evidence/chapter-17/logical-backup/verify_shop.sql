\pset pager off
SELECT current_database() AS database, version() AS version;

\echo '== tables =='
SELECT table_name FROM information_schema.tables
 WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY 1;

\echo '== views =='
SELECT table_name FROM information_schema.views
 WHERE table_schema = 'public' ORDER BY 1;

\echo '== row counts =='
SELECT 'customers' AS t, count(*) AS n FROM customers
UNION ALL SELECT 'products', count(*) FROM products
UNION ALL SELECT 'orders', count(*) FROM orders
UNION ALL SELECT 'order_items', count(*) FROM order_items
ORDER BY t;

\echo '== constraints =='
SELECT conrelid::regclass AS tbl, conname, contype
  FROM pg_constraint
 WHERE connamespace = 'public'::regnamespace
 ORDER BY 1, 2;

\echo '== indexes =='
SELECT tablename, indexname
  FROM pg_indexes WHERE schemaname = 'public' ORDER BY 1, 2;

\echo '== invariants (all expected 0 unless noted) =='
SELECT count(*) AS orders_without_items
  FROM orders o WHERE NOT EXISTS (SELECT 1 FROM order_items i WHERE i.order_id = o.order_id);
SELECT count(*) AS total_amount_mismatches
  FROM orders o
 WHERE o.total_amount <> COALESCE((SELECT sum(i.qty * i.unit_price)
                                     FROM order_items i WHERE i.order_id = o.order_id), 0);
SELECT count(*) AS nonpositive_price_products FROM products WHERE unit_price <= 0;
SELECT count(*) AS orphan_order_items
  FROM order_items i LEFT JOIN orders o USING (order_id)
 WHERE o.order_id IS NULL;
SELECT count(*) AS invalid_order_status
  FROM orders WHERE status NOT IN ('pending','paid','shipped','cancelled');

\echo '== business aggregates =='
SELECT count(*) AS paid_orders, sum(total_amount) AS paid_revenue
  FROM orders WHERE status = 'paid';
SELECT count(DISTINCT customer_id) AS customers_with_orders FROM orders;

\echo '== identity sequence state =='
SELECT sequencename, last_value FROM pg_sequences ORDER BY 1;

\echo '== extensions =='
SELECT extname, extversion FROM pg_extension ORDER BY 1;
