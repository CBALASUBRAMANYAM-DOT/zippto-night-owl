-- Q1
SELECT count(*) FROM orders;
-- Q2
SELECT city, round(sum(gmv-refunded),2) AS net_gmv FROM orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*avg((period='night')::INT),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4
SELECT period, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q5
SELECT period, round(100*avg(on_time),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q6
WITH v AS (SELECT period, count(*) n, sum(net_revenue-rider_cost-packaging) cm FROM orders WHERE since_launch GROUP BY 1)
SELECT period, round((cm - CASE WHEN period='night' THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0 END)/n,2) AS cm_per_order FROM v ORDER BY 1;
-- Q7
WITH v AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-packaging) cm FROM orders WHERE since_launch AND period='night' GROUP BY 1),
f AS (SELECT city, sum(store_cost) cost FROM store_nights GROUP BY 1)
SELECT city, round((cm-cost)/n,2) AS night_cm_per_order FROM v JOIN f USING (city) ORDER BY 2;
-- Q8
SELECT round(100.0*avg((n>=2)::INT),2) AS repeat_pct, count(*) AS night_customers
FROM (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1);
-- Q9
SELECT period, round(100*sum(refunded)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q10
SELECT (SELECT count(*) FROM s2) - (SELECT count(*) FROM s3) AS duplicates_removed;
-- Q11
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH n AS (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1),
g AS (SELECT experiment_group, sum(coalesce(n,0))*1.0/count(*) AS per_user FROM exp LEFT JOIN n USING (customer_id) GROUP BY 1)
SELECT experiment_group, round(per_user,4) AS night_orders_per_user,
  round(100*(per_user/(SELECT per_user FROM g WHERE experiment_group='control')-1),2) AS lift_pct FROM g ORDER BY 1;
