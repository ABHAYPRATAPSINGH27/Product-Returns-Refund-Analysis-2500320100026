-- Q1: Overall return KPIs (delivered orders only)
SELECT COUNT(*) AS delivered_orders, SUM(quantity) AS units_sold, SUM(returned_units) AS returned_units,
       ROUND(100.0*SUM(returned_units)/SUM(quantity),2) AS return_rate_pct,
       ROUND(SUM(refund_amount),2) AS total_refund, ROUND(SUM(net_sales),2) AS net_sales,
       ROUND(100.0*SUM(refund_amount)/SUM(net_sales),2) AS refund_pct_of_sales
FROM v_order_returns;

-- Q2: Return rate by product (top 10, products with at least 50 units sold)
SELECT p.product_id, p.product_name, p.category, SUM(v.quantity) AS units_sold, SUM(v.returned_units) AS returned_units,
       ROUND(100.0*SUM(v.returned_units)/SUM(v.quantity),2) AS return_rate_pct
FROM v_order_returns v JOIN dim_product p ON p.product_id = v.product_id
GROUP BY p.product_id, p.product_name, p.category
HAVING SUM(v.quantity) >= 50
ORDER BY return_rate_pct DESC, p.product_id
LIMIT 10;

-- Q3: Return rate and refund by category
SELECT p.category, SUM(v.quantity) AS units_sold, SUM(v.returned_units) AS returned_units,
       ROUND(100.0*SUM(v.returned_units)/SUM(v.quantity),2) AS return_rate_pct,
       ROUND(SUM(v.refund_amount),2) AS total_refund
FROM v_order_returns v JOIN dim_product p ON p.product_id = v.product_id
GROUP BY p.category ORDER BY return_rate_pct DESC;

-- Q4: Top 5 return reasons with share of all returns (window function)
SELECT d.reason_name, COUNT(*) AS return_records, SUM(r.return_qty) AS returned_units,
       ROUND(100.0*COUNT(*)/SUM(COUNT(*)) OVER (),2) AS share_pct, ROUND(SUM(r.refund_amount),2) AS refund_value
FROM fact_returns r JOIN dim_reason d ON d.reason_id = r.reason_id
GROUP BY d.reason_name ORDER BY return_records DESC, d.reason_name
LIMIT 5;

-- Q5: Monthly return rate (by order month) with 3-month moving average (window function)
WITH m AS (
  SELECT order_month, SUM(quantity) AS units_sold, SUM(returned_units) AS returned_units,
         100.0*SUM(returned_units)/SUM(quantity) AS rate
  FROM v_order_returns GROUP BY order_month)
SELECT order_month, units_sold, returned_units, ROUND(rate,2) AS return_rate_pct,
       ROUND(AVG(rate) OVER (ORDER BY order_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),2) AS moving_avg_3m
FROM m ORDER BY order_month;

-- Q6: Top 3 products by refund value inside each category (RANK window function)
SELECT * FROM (
  SELECT p.category, p.product_name, ROUND(SUM(v.refund_amount),2) AS refund_value,
         RANK() OVER (PARTITION BY p.category ORDER BY SUM(v.refund_amount) DESC) AS rank_in_category
  FROM v_order_returns v JOIN dim_product p ON p.product_id = v.product_id
  GROUP BY p.category, p.product_name) t
WHERE rank_in_category <= 3 ORDER BY category, rank_in_category;

-- Q7: Partial vs full returns
SELECT CASE WHEN r.return_qty < o.quantity THEN 'Partial return' ELSE 'Full return' END AS return_type,
       COUNT(*) AS return_records, ROUND(SUM(r.refund_amount),2) AS refund_value
FROM fact_returns r JOIN fact_orders o ON o.order_id = r.order_id
GROUP BY CASE WHEN r.return_qty < o.quantity THEN 'Partial return' ELSE 'Full return' END
ORDER BY return_type;

-- Q8: Orders with repeated returns (more than one return record)
SELECT r.order_id, COUNT(*) AS return_records, SUM(r.return_qty) AS returned_units, MAX(o.quantity) AS ordered_units
FROM fact_returns r JOIN fact_orders o ON o.order_id = r.order_id
GROUP BY r.order_id HAVING COUNT(*) > 1 ORDER BY r.order_id;
