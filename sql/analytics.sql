-- Requires MySQL 8.0+ (window functions).
USE sales_analytics;

-- 1. Headline KPIs
SELECT
    ROUND(SUM(sales), 2)                                  AS total_sales,
    ROUND(SUM(profit), 2)                                 AS total_profit,
    ROUND(100 * SUM(profit) / SUM(sales), 2)              AS profit_margin_pct,
    SUM(quantity)                                         AS total_quantity,
    COUNT(DISTINCT order_id)                              AS total_orders,
    COUNT(DISTINCT customer_id)                           AS total_customers,
    ROUND(SUM(sales) / COUNT(DISTINCT order_id), 2)       AS avg_order_value
FROM fact_sales;

-- 2. Monthly sales and profit with month-over-month growth
SELECT
    month,
    total_sales,
    total_profit,
    ROUND(100 * (total_sales - LAG(total_sales) OVER (ORDER BY month))
          / NULLIF(LAG(total_sales) OVER (ORDER BY month), 0), 2) AS sales_mom_pct
FROM vw_monthly_sales
ORDER BY month;

-- 3. Yearly sales, profit and year-over-year growth
SELECT
    YEAR(order_date)                  AS year,
    ROUND(SUM(sales), 2)              AS total_sales,
    ROUND(SUM(profit), 2)             AS total_profit,
    ROUND(100 * (SUM(sales) - LAG(SUM(sales)) OVER (ORDER BY YEAR(order_date)))
          / NULLIF(LAG(SUM(sales)) OVER (ORDER BY YEAR(order_date)), 0), 2) AS sales_yoy_pct
FROM fact_sales
GROUP BY YEAR(order_date)
ORDER BY year;

-- 4. Running total of sales by month
SELECT
    month,
    total_sales,
    ROUND(SUM(total_sales) OVER (ORDER BY month), 2) AS running_sales
FROM vw_monthly_sales
ORDER BY month;

-- 5. Top 10 products by sales
SELECT product_name, total_sales, total_profit, total_quantity, profit_margin_pct
FROM vw_product_performance
ORDER BY total_sales DESC
LIMIT 10;

-- 6. Top 10 loss-making products
SELECT product_name, total_sales, total_profit
FROM vw_product_performance
WHERE total_profit < 0
ORDER BY total_profit ASC
LIMIT 10;

-- 7. Profit margin by sub-category (worst first)
SELECT
    category,
    sub_category,
    ROUND(SUM(sales), 2)  AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(100 * SUM(profit) / NULLIF(SUM(sales), 0), 2) AS profit_margin_pct
FROM fact_sales
GROUP BY category, sub_category
ORDER BY profit_margin_pct ASC;

-- 8. Does discounting destroy profit?
SELECT
    CASE
        WHEN discount = 0    THEN '0%'
        WHEN discount <= 0.2 THEN '1-20%'
        WHEN discount <= 0.4 THEN '21-40%'
        ELSE '40%+'
    END                             AS discount_band,
    COUNT(*)                        AS line_items,
    ROUND(SUM(sales), 2)            AS total_sales,
    ROUND(SUM(profit), 2)           AS total_profit,
    ROUND(AVG(profit), 2)           AS avg_profit_per_item
FROM fact_sales
GROUP BY discount_band
ORDER BY MIN(discount);

-- 9. Customer segments
SELECT
    segment,
    COUNT(DISTINCT customer_id) AS customers,
    COUNT(DISTINCT order_id)    AS orders,
    ROUND(SUM(sales), 2)        AS total_sales,
    ROUND(SUM(profit), 2)       AS total_profit
FROM fact_sales
GROUP BY segment
ORDER BY total_sales DESC;

-- 10. Top 10 customers by sales, with rank
SELECT *
FROM (
    SELECT
        customer_id,
        customer_name,
        ROUND(SUM(sales), 2)  AS total_sales,
        ROUND(SUM(profit), 2) AS total_profit,
        DENSE_RANK() OVER (ORDER BY SUM(sales) DESC) AS sales_rank
    FROM fact_sales
    GROUP BY customer_id, customer_name
) ranked
WHERE sales_rank <= 10
ORDER BY sales_rank;

-- 11. Repeat customers: how many placed more than one order?
SELECT
    CASE WHEN orders = 1 THEN 'One-time' ELSE 'Repeat' END AS customer_type,
    COUNT(*) AS customers
FROM (
    SELECT customer_id, COUNT(DISTINCT order_id) AS orders
    FROM fact_sales
    GROUP BY customer_id
) t
GROUP BY customer_type;

-- 12. Shipping performance by ship mode
SELECT
    ship_mode,
    COUNT(DISTINCT order_id)       AS orders,
    ROUND(AVG(shipping_days), 2)   AS avg_shipping_days,
    ROUND(SUM(sales), 2)           AS total_sales,
    ROUND(SUM(profit), 2)          AS total_profit
FROM fact_sales
GROUP BY ship_mode
ORDER BY avg_shipping_days;

-- 13. Return rate by category (orders flagged from the Returns sheet)
SELECT
    category,
    COUNT(DISTINCT order_id)                                   AS orders,
    COUNT(DISTINCT CASE WHEN is_returned = 1 THEN order_id END) AS returned_orders,
    ROUND(100 * COUNT(DISTINCT CASE WHEN is_returned = 1 THEN order_id END)
          / COUNT(DISTINCT order_id), 2)                       AS return_rate_pct
FROM fact_sales
GROUP BY category
ORDER BY return_rate_pct DESC;
