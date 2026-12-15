-- Oracle version of the same star schema (run in SQL Developer / SQL*Plus).
CREATE TABLE dim_product (
  product_id VARCHAR2(10) PRIMARY KEY, product_name VARCHAR2(100) NOT NULL,
  category VARCHAR2(30) NOT NULL CHECK (category IN ('Electronics','Fashion','Home & Kitchen','Beauty','Sports')),
  list_price NUMBER(10,2) NOT NULL CHECK (list_price > 0));
CREATE TABLE dim_reason (reason_id NUMBER PRIMARY KEY, reason_name VARCHAR2(40) NOT NULL UNIQUE);
CREATE TABLE fact_orders (
  order_id VARCHAR2(15) PRIMARY KEY, order_date DATE NOT NULL, order_month VARCHAR2(7) NOT NULL,
  customer_id VARCHAR2(10) NOT NULL, product_id VARCHAR2(10) NOT NULL REFERENCES dim_product(product_id),
  quantity NUMBER(4) NOT NULL CHECK (quantity > 0), unit_price NUMBER(10,2) NOT NULL CHECK (unit_price > 0),
  discount_pct NUMBER(5,2) NOT NULL CHECK (discount_pct BETWEEN 0 AND 100),
  region VARCHAR2(10) NOT NULL CHECK (region IN ('North','South','East','West')),
  status VARCHAR2(15) NOT NULL CHECK (status IN ('Delivered','Cancelled')),
  net_sales NUMBER(12,2) NOT NULL CHECK (net_sales >= 0));
CREATE TABLE fact_returns (
  return_id VARCHAR2(15) PRIMARY KEY, order_id VARCHAR2(15) NOT NULL REFERENCES fact_orders(order_id),
  return_date DATE NOT NULL, return_qty NUMBER(4) NOT NULL CHECK (return_qty > 0),
  reason_id NUMBER NOT NULL REFERENCES dim_reason(reason_id), refund_amount NUMBER(12,2) NOT NULL CHECK (refund_amount >= 0));
CREATE OR REPLACE VIEW v_order_returns AS
SELECT o.order_id, o.order_month, o.region, o.product_id, o.quantity, o.net_sales,
       NVL(r.ru,0) AS returned_units, NVL(r.rf,0) AS refund_amount
FROM fact_orders o
LEFT JOIN (SELECT order_id, SUM(return_qty) ru, SUM(refund_amount) rf FROM fact_returns GROUP BY order_id) r
       ON r.order_id = o.order_id
WHERE o.status = 'Delivered';
-- Load the CSV files with SQL Developer "Import Data" (dates: YYYY-MM-DD).
-- In queries.sql replace "LIMIT n" with "FETCH FIRST n ROWS ONLY" and ROUND(100.0*..) works unchanged.
