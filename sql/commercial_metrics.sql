-- Retailer-reported sales, not Ferrero manufacturer net sales.
SELECT period, SUM(sales_value) AS retail_sales_usd,
       SUM(quantity) AS units, SUM(retail_discount) AS retailer_discount_usd,
       SUM(pre_retail_discount_proxy) AS pre_retail_discount_proxy_usd
FROM fact_sales GROUP BY period ORDER BY period;

-- Panel-store reach: observed selling stores / all active panel stores in period.
WITH panel AS (
    SELECT period, COUNT(DISTINCT store_id) AS active_stores FROM fact_sales GROUP BY period
)
SELECT s.period, s.department, s.product_category,
       COUNT(DISTINCT s.store_id) AS selling_stores,
       MAX(p.active_stores) AS panel_stores,
       COUNT(DISTINCT s.store_id)::DOUBLE / MAX(p.active_stores) AS panel_store_reach,
       SUM(s.sales_value) AS retail_sales_usd
FROM sales_enriched s JOIN panel p USING(period)
GROUP BY s.period,s.department,s.product_category;

-- External market context: do not join with retail facts.
SELECT country, sector, year, enterprises, turnover_eur_m
FROM market_observations ORDER BY country, sector, year;
