-- Builds the star schema of one dataset from its staging lines.
-- The caller has already removed the older rows of this dataset.
-- ANALYZE refreshes the row counts that PostgreSQL uses to choose fast joins.

ANALYZE staging_order_lines;

INSERT INTO dim_date (day, week_start, month_start, quarter, year, weekday)
SELECT day::date,
       date_trunc('week', day)::date,
       date_trunc('month', day)::date,
       EXTRACT(quarter FROM day),
       EXTRACT(year FROM day),
       EXTRACT(isodow FROM day)
FROM (
    SELECT generate_series(MIN(order_date), MAX(order_date), interval '1 day') AS day
    FROM staging_order_lines
    WHERE dataset_key = :dataset_key
) AS days
ON CONFLICT (day) DO NOTHING;

-- A customer's country is the one on their most recent line.
INSERT INTO dim_customer (dataset_key, customer_ref, country, first_order_date)
SELECT dataset_key,
       customer_ref,
       (array_agg(country ORDER BY ordered_at DESC))[1],
       MIN(order_date) FILTER (WHERE NOT is_return)
FROM staging_order_lines
WHERE dataset_key = :dataset_key AND customer_ref IS NOT NULL AND excluded_because IS NULL
GROUP BY dataset_key, customer_ref;

-- Descriptions vary between lines; the most common one names the product.
INSERT INTO dim_product (dataset_key, sku, description)
SELECT dataset_key, sku, COALESCE(mode() WITHIN GROUP (ORDER BY description), sku)
FROM staging_order_lines
WHERE dataset_key = :dataset_key AND excluded_because IS NULL
GROUP BY dataset_key, sku;

ANALYZE dim_customer;

ANALYZE dim_product;

INSERT INTO fact_order_lines (
    dataset_key, line_number, order_ref, order_date, customer_key, product_key, country,
    quantity, net_amount, is_return
)
SELECT s.dataset_key, s.line_number, s.order_ref, s.order_date, c.customer_key, p.product_key,
       s.country, s.quantity, s.quantity * s.unit_price - s.discount, s.is_return
FROM staging_order_lines s
JOIN dim_product p ON p.dataset_key = s.dataset_key AND p.sku = s.sku
LEFT JOIN dim_customer c ON c.dataset_key = s.dataset_key AND c.customer_ref = s.customer_ref
WHERE s.dataset_key = :dataset_key AND s.excluded_because IS NULL;

ANALYZE fact_order_lines;
