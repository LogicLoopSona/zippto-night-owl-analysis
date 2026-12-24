-- Q01
SELECT COUNT(*) AS delivered_orders FROM orders;
-- Q02
SELECT city, ROUND(SUM(gmv-refund),2) AS net_gmv,
       RANK() OVER (ORDER BY SUM(gmv-refund) DESC) AS rank
FROM launch_orders GROUP BY city ORDER BY rank;
-- Q03
SELECT SUM(period='Night') AS night_orders, COUNT(*) AS total_orders,
       100.0*SUM(period='Night')/COUNT(*) AS night_share_pct FROM launch_orders;
-- Q04
SELECT period, COUNT(*) AS orders, AVG(gmv) AS aov
FROM launch_orders GROUP BY period ORDER BY period;
-- Q05
SELECT period, SUM(on_time) AS on_time_orders, COUNT(*) AS orders,
       100.0*AVG(on_time) AS on_time_pct
FROM launch_orders GROUP BY period ORDER BY period;
-- Q06
WITH a AS (
  SELECT period, COUNT(*) AS orders, SUM(revenue) AS revenue,
         SUM(rider_cost) AS rider_cost, SUM(packaging) AS packaging,
         SUM(base_cm) AS base_cm FROM launch_orders GROUP BY period
), b AS (SELECT SUM(fixed_cost) AS cost FROM store_nights)
SELECT period, orders, revenue, rider_cost, packaging,
       CASE WHEN period='Night' THEN cost ELSE 0 END AS fixed_cost,
       base_cm-CASE WHEN period='Night' THEN cost ELSE 0 END AS total_cm,
       (base_cm-CASE WHEN period='Night' THEN cost ELSE 0 END)/orders AS cm_per_order
FROM a CROSS JOIN b ORDER BY period;
-- Q07
WITH a AS (
 SELECT city,COUNT(*) AS orders,SUM(base_cm) AS base_cm
 FROM launch_orders WHERE period='Night' GROUP BY city
), b AS (SELECT city,SUM(fixed_cost) AS fixed_cost FROM store_nights GROUP BY city)
SELECT a.city,orders,base_cm,fixed_cost,(base_cm-fixed_cost)/orders AS cm_per_order
FROM a JOIN b USING(city) ORDER BY cm_per_order;
-- Q08
WITH a AS (
 SELECT customer_id,COUNT(*) AS n FROM launch_orders
 WHERE period='Night' GROUP BY customer_id
)
SELECT COUNT(*) AS night_customers,SUM(n>=2) AS repeat_customers,
       100.0*AVG(n>=2) AS repeat_rate_pct FROM a;
-- Q09
SELECT period,SUM(gmv) AS gmv,SUM(refund) AS refunded_gmv,
       100.0*SUM(refund)/SUM(gmv) AS refund_rate_pct
FROM launch_orders GROUP BY period ORDER BY period;
-- Q10
SELECT value AS duplicate_rows_removed FROM audit WHERE metric='duplicate_rows';
-- Q11
SELECT value AS raw_utc_rows FROM audit WHERE metric='raw_utc_rows';
-- Q12
WITH n AS (
 SELECT customer_id,COUNT(*) AS orders FROM launch_orders
 WHERE period='Night' GROUP BY customer_id
), a AS (
 SELECT experiment_group,COUNT(*) AS assigned_users,SUM(COALESCE(n.orders,0)) AS night_orders,
        AVG(COALESCE(n.orders,0)*1.0) AS orders_per_user
 FROM assignment LEFT JOIN n USING(customer_id) GROUP BY experiment_group
), b AS (
 SELECT MAX(CASE WHEN experiment_group='control' THEN orders_per_user END) AS control_mean FROM a
)
SELECT a.*,100.0*(orders_per_user/control_mean-1) AS lift_vs_control_pct
FROM a CROSS JOIN b ORDER BY experiment_group;
