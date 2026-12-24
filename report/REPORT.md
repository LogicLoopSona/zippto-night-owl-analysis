# Zippto Night Owl | decision report

Official v1.1 challenge data. Launch 28 Sep–22 Nov 2026 IST.

## CFO memo (one-page equivalent)

**To:** Chief Financial Officer · **Subject:** Night Owl rollout decision · **Period:** 28 Sep–22 Nov 2026

**Recommendation:** Hold national expansion. Run a four-week matched-store/time-block Bengaluru pilot; investigate consolidating night coverage elsewhere, but validate actual costs and capacity first.

**Evidence:** 29,343 night orders (16.89% share); 85.72% repeat; 80.31% on-time versus 66.58% by day. Night total CM is −INR 631,513 (−INR 21.52/order), versus +INR 97.17/order by day. Variable CM INR 48.71/order does not absorb INR 2.061m fixed cost across 896 store-nights. Break-even 47.22 orders/store-night versus 32.75 actual, a 44.18% volume gap at unchanged economics. Bengaluru is closest (44.96 vs 46.57).

**Experiment:** +14.85% night orders per assigned user for free delivery; profitability and uncertainty are not established. Keep offer in controlled experiment.

**Gates:** positive contribution across multiple weeks, stable SLA, no unacceptable refund-rate increase; measure day-order displacement and incremental costs. Finance validates costs, operations owns staffing, analytics owns causal evaluation. Do not infer national forecasts or store-specific profitability from city averages.

## Official answers and executable SQL

### Q01 · Clean delivered orders (16 weeks)

316,981 delivered orders.

```sql
SELECT COUNT(*) AS delivered_orders FROM orders;
```

### Q02 · Ranked city net GMV since launch

1. Bengaluru: INR 32,123,771.74; 2. Mumbai: INR 29,164,027.49; 3. Gurugram: INR 17,017,372.66; 4. Hyderabad: INR 16,815,852.52

```sql
SELECT city, ROUND(SUM(gmv-refund),2) AS net_gmv,
       RANK() OVER (ORDER BY SUM(gmv-refund) DESC) AS rank
FROM launch_orders GROUP BY city ORDER BY rank;
```

### Q03 · Night share since launch

16.89% (29,343 of 173,726 delivered orders).

```sql
SELECT SUM(period='Night') AS night_orders, COUNT(*) AS total_orders,
       100.0*SUM(period='Night')/COUNT(*) AS night_share_pct FROM launch_orders;
```

### Q04 · Average order value

Day: INR 575.30 · Night: INR 475.08

```sql
SELECT period, COUNT(*) AS orders, AVG(gmv) AS aov
FROM launch_orders GROUP BY period ORDER BY period;
```

### Q05 · On-time delivery

Day: 66.58% (96,136/144,383) · Night: 80.31% (23,566/29,343)

```sql
SELECT period, SUM(on_time) AS on_time_orders, COUNT(*) AS orders,
       100.0*AVG(on_time) AS on_time_pct
FROM launch_orders GROUP BY period ORDER BY period;
```

### Q06 · Contribution margin per order

Day: INR 97.17; total INR 14,030,313.76 · Night: INR -21.52; total INR -631,513.43

```sql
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
```

### Q07 · Worst city for night contribution

Hyderabad: INR -52.14/order. Other cities: Gurugram INR -50.65; Mumbai INR -9.41; Bengaluru INR -1.77

```sql
WITH a AS (
 SELECT city,COUNT(*) AS orders,SUM(base_cm) AS base_cm
 FROM launch_orders WHERE period='Night' GROUP BY city
), b AS (SELECT city,SUM(fixed_cost) AS fixed_cost FROM store_nights GROUP BY city)
SELECT a.city,orders,base_cm,fixed_cost,(base_cm-fixed_cost)/orders AS cm_per_order
FROM a JOIN b USING(city) ORDER BY cm_per_order;
```

### Q08 · Night repeat rate

85.72% (7,687/8,968 customers).

```sql
WITH a AS (
 SELECT customer_id,COUNT(*) AS n FROM launch_orders
 WHERE period='Night' GROUP BY customer_id
)
SELECT COUNT(*) AS night_customers,SUM(n>=2) AS repeat_customers,
       100.0*AVG(n>=2) AS repeat_rate_pct FROM a;
```

### Q09 · Refund rate

Day: 1.81% (INR 1,503,782.75 refunded) · Night: 2.72% (INR 378,998.28 refunded)

```sql
SELECT period,SUM(gmv) AS gmv,SUM(refund) AS refunded_gmv,
       100.0*SUM(refund)/SUM(gmv) AS refund_rate_pct
FROM launch_orders GROUP BY period ORDER BY period;
```

### Q10 · Duplicate order rows removed

3,702 rows.

```sql
SELECT value AS duplicate_rows_removed FROM audit WHERE metric='duplicate_rows';
```

### Q11 · Raw UTC timestamp rows

102,224 rows.

```sql
SELECT value AS raw_utc_rows FROM audit WHERE metric='raw_utc_rows';
```

### Q12 · Free-delivery experiment

Control: 0.6501 night orders/assigned user (13,589/20,902); free delivery: 0.7467 (15,754/21,098); relative lift 14.85%.

```sql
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
```

## Methodology

Deduplicate order_id after normalized city and timestamp fields; remove tests, cancelled and refund event rows from delivered counts. Convert explicit UTC to IST; link negative refunds to originals using -R suffix. Night 00:00–04:00 IST (end exclusive). Full 896 store-night calendar includes zero-order nights. Q6 uses stated cost sheet: 22% of (GMV − discount) + delivery fee less rider, packaging and fixed cost. Refunds treated separately. Experiment denominator includes all assigned users. AI-assisted implementation; participant independent reproduction required. Raw data not in public repo.
