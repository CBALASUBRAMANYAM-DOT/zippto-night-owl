import duckdb
con=duckdb.connect(); con.execute(open('sql/01_clean.sql').read())
# store cost is allocated over each store-night's orders (the data has no empty store-nights)
con.execute("""COPY (SELECT order_id, customer_id, store_id, city, ist, period, gmv, refunded, on_time, experiment_group,
 net_revenue-rider_cost-packaging
 - CASE WHEN period='night' THEN 2300.0/count(*) OVER (PARTITION BY store_id, ist::DATE, period) ELSE 0 END AS margin
 FROM orders) TO 'clean.parquet' (FORMAT parquet, COMPRESSION zstd)""")
