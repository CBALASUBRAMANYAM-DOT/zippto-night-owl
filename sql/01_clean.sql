-- Run from the repo root. Raw files are in data/.
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/orders.csv', header=true, types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE stores AS SELECT * FROM 'data/stores.csv';
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM 'data/cost_rider_by_hour.csv';
CREATE OR REPLACE TABLE exp AS SELECT * FROM 'data/experiment_assignment.csv';

-- 1. UTC rows end in 'Z' (legacy_pos): add 5h30 to get IST
CREATE OR REPLACE TABLE s1 AS
SELECT * EXCLUDE (city, created_at),
  CASE WHEN created_at LIKE '%Z'
       THEN CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL 330 MINUTE
       ELSE CAST(created_at AS TIMESTAMP) END AS ist,
  CASE lower(trim(city))
       WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
       WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
       WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
       WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city
FROM raw;
-- 2. remove test orders
CREATE OR REPLACE TABLE s2 AS SELECT * FROM s1 WHERE NOT is_test;
-- 3. keep one row per order and status (refund rows have their own '-R' id)
CREATE OR REPLACE TABLE s3 AS SELECT * FROM s2
QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system) = 1;

CREATE OR REPLACE TABLE refunds AS
SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refunded FROM s3 WHERE status='REFUNDED' GROUP BY 1;

-- one row per delivered order: everything else reads from this
CREATE OR REPLACE TABLE orders AS
SELECT o.order_id, o.customer_id, o.store_id, o.city, o.ist, o.gmv, o.discount, o.delivery_fee,
  o.promised_minutes, o.delivered_minutes,
  coalesce(r.refunded,0) AS refunded,
  CASE WHEN hour(o.ist)<4 THEN 'night' ELSE 'day' END AS period,
  o.ist >= TIMESTAMP '2026-09-28' AS since_launch,
  (o.delivered_minutes <= o.promised_minutes)::INT AS on_time,
  0.22*(o.gmv-o.discount) + o.delivery_fee AS net_revenue,
  c.rider_cost_per_order AS rider_cost, 7.0 AS packaging,
  e.experiment_group
FROM s3 o
LEFT JOIN refunds r USING (order_id)
JOIN rider_cost c ON c.hour = hour(o.ist)
LEFT JOIN exp e USING (customer_id)
WHERE o.status='DELIVERED';

-- every night-enabled store x every night since launch, including empty ones
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, d::DATE AS night, 2300.0 AS store_cost
FROM stores s, range(TIMESTAMP '2026-09-28', (SELECT max(date_trunc('day',ist)) FROM orders) + INTERVAL 1 DAY, INTERVAL 1 DAY) t(d)
WHERE s.night_enabled;
