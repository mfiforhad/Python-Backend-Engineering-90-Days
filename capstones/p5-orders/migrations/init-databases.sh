#!/bin/bash
set -euo pipefail
migration_dir=/migrations
if [[ ! -f "$migration_dir/orders.sql" ]]; then
  migration_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres <<'SQL'
CREATE USER p5_orders_app WITH PASSWORD 'p5_orders_local_only' NOSUPERUSER;
CREATE USER p5_payments_app WITH PASSWORD 'p5_payments_local_only' NOSUPERUSER;
CREATE USER p5_inventory_app WITH PASSWORD 'p5_inventory_local_only' NOSUPERUSER;
CREATE DATABASE p5_orders OWNER p5_orders_app;
CREATE DATABASE p5_payments OWNER p5_payments_app;
CREATE DATABASE p5_inventory OWNER p5_inventory_app;
SQL
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname p5_orders -f "$migration_dir/orders.sql"
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname p5_payments -f "$migration_dir/payments.sql"
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname p5_inventory -f "$migration_dir/inventory.sql"
