-- Run once, or let src/load.py run it automatically (statements are idempotent).
-- Create the database first:  CREATE DATABASE sales_analytics;

CREATE TABLE IF NOT EXISTS fact_sales (
    row_id          INT            NOT NULL,
    order_id        VARCHAR(20)    NOT NULL,
    order_date      DATE           NOT NULL,
    ship_date       DATE           NOT NULL,
    ship_mode       VARCHAR(30)    NOT NULL,
    customer_id     VARCHAR(20)    NOT NULL,
    customer_name   VARCHAR(100)   NOT NULL,
    segment         VARCHAR(30)    NOT NULL,
    country_region  VARCHAR(50)    NOT NULL,
    city            VARCHAR(100)   NOT NULL,
    state_province  VARCHAR(100)   NOT NULL,
    postal_code     VARCHAR(10)    NULL,
    region          VARCHAR(30)    NOT NULL,
    product_id      VARCHAR(30)    NOT NULL,
    category        VARCHAR(50)    NOT NULL,
    sub_category    VARCHAR(50)    NOT NULL,
    product_name    VARCHAR(255)   NOT NULL,
    sales           DECIMAL(12,4)  NOT NULL,
    quantity        INT            NOT NULL,
    discount        DECIMAL(4,2)   NOT NULL,
    profit          DECIMAL(12,4)  NOT NULL,
    shipping_days   INT            NOT NULL,
    is_returned     TINYINT(1)     NOT NULL DEFAULT 0,
    PRIMARY KEY (row_id),
    INDEX idx_order_id (order_id),
    INDEX idx_order_date (order_date),
    INDEX idx_customer_id (customer_id),
    INDEX idx_product_id (product_id),
    INDEX idx_region (region),
    INDEX idx_category (category, sub_category)
);

CREATE OR REPLACE VIEW vw_monthly_sales AS
SELECT
    DATE_FORMAT(order_date, '%Y-%m') AS month,
    ROUND(SUM(sales), 2)             AS total_sales,
    ROUND(SUM(profit), 2)            AS total_profit,
    COUNT(DISTINCT order_id)         AS total_orders
FROM fact_sales
GROUP BY DATE_FORMAT(order_date, '%Y-%m');

CREATE OR REPLACE VIEW vw_product_performance AS
SELECT
    product_name,
    category,
    sub_category,
    ROUND(SUM(sales), 2)  AS total_sales,
    ROUND(SUM(profit), 2) AS total_profit,
    SUM(quantity)         AS total_quantity,
    ROUND(100 * SUM(profit) / NULLIF(SUM(sales), 0), 2) AS profit_margin_pct
FROM fact_sales
GROUP BY product_name, category, sub_category;
