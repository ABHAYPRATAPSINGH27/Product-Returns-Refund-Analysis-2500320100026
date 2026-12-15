-- Star schema: 2 dimension tables + 2 fact tables (tested on SQLite; Oracle version in sql/schema_oracle.sql)
DROP VIEW IF EXISTS v_order_returns;
DROP TABLE IF EXISTS fact_returns; DROP TABLE IF EXISTS fact_orders;
DROP TABLE IF EXISTS dim_reason;   DROP TABLE IF EXISTS dim_product;

CREATE TABLE dim_product (
  product_id   VARCHAR(10) PRIMARY KEY,
  product_name VARCHAR(100) NOT NULL,
  category     VARCHAR(30) NOT NULL CHECK (category IN ('Electronics','Fashion','Home & Kitchen','Beauty','Sports')),
  list_price   NUMERIC(10,2) NOT NULL CHECK (list_price > 0));

CREATE TABLE dim_reason (
  reason_id   INTEGER PRIMARY KEY,
  reason_name VARCHAR(40) NOT NULL UNIQUE);

CREATE TABLE fact_orders (
  order_id     VARCHAR(15) PRIMARY KEY,
  order_date   DATE NOT NULL,
  order_month  VARCHAR(7) NOT NULL,
  customer_id  VARCHAR(10) NOT NULL,
  product_id   VARCHAR(10) NOT NULL REFERENCES dim_product(product_id),
  quantity     INTEGER NOT NULL CHECK (quantity > 0),
  unit_price   NUMERIC(10,2) NOT NULL CHECK (unit_price > 0),
  discount_pct NUMERIC(5,2) NOT NULL CHECK (discount_pct BETWEEN 0 AND 100),
  region       VARCHAR(10) NOT NULL CHECK (region IN ('North','South','East','West')),
  status       VARCHAR(15) NOT NULL CHECK (status IN ('Delivered','Cancelled')),
  net_sales    NUMERIC(12,2) NOT NULL CHECK (net_sales >= 0));

CREATE TABLE fact_returns (
  return_id     VARCHAR(15) PRIMARY KEY,
  order_id      VARCHAR(15) NOT NULL REFERENCES fact_orders(order_id),
  return_date   DATE NOT NULL,
  return_qty    INTEGER NOT NULL CHECK (return_qty > 0),
  reason_id     INTEGER NOT NULL REFERENCES dim_reason(reason_id),
  refund_amount NUMERIC(12,2) NOT NULL CHECK (refund_amount >= 0));

-- One row per delivered order with its total returns (0 if none)
CREATE VIEW v_order_returns AS
SELECT o.order_id, o.order_month, o.region, o.product_id, o.quantity, o.net_sales,
       COALESCE(r.ru,0) AS returned_units, COALESCE(r.rf,0) AS refund_amount
FROM fact_orders o
LEFT JOIN (SELECT order_id, SUM(return_qty) ru, SUM(refund_amount) rf FROM fact_returns GROUP BY order_id) r
       ON r.order_id = o.order_id
WHERE o.status = 'Delivered';
