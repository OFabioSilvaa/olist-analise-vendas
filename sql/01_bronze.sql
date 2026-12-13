-- =============================================================
-- CAMADA BRONZE
-- Dados brutos da Olist, exatamente como vieram do Kaggle.
-- Só leitura dos CSVs: nenhum tratamento aqui.
-- =============================================================

CREATE SCHEMA IF NOT EXISTS bronze;

CREATE OR REPLACE TABLE bronze.orders AS
SELECT * FROM read_csv_auto('data/raw/olist_orders_dataset.csv', header = true);

CREATE OR REPLACE TABLE bronze.order_items AS
SELECT * FROM read_csv_auto('data/raw/olist_order_items_dataset.csv', header = true);

CREATE OR REPLACE TABLE bronze.order_payments AS
SELECT * FROM read_csv_auto('data/raw/olist_order_payments_dataset.csv', header = true);

CREATE OR REPLACE TABLE bronze.order_reviews AS
SELECT * FROM read_csv_auto('data/raw/olist_order_reviews_dataset.csv', header = true);

CREATE OR REPLACE TABLE bronze.customers AS
SELECT * FROM read_csv_auto('data/raw/olist_customers_dataset.csv', header = true);

CREATE OR REPLACE TABLE bronze.products AS
SELECT * FROM read_csv_auto('data/raw/olist_products_dataset.csv', header = true);

CREATE OR REPLACE TABLE bronze.sellers AS
SELECT * FROM read_csv_auto('data/raw/olist_sellers_dataset.csv', header = true);

CREATE OR REPLACE TABLE bronze.category_translation AS
SELECT * FROM read_csv_auto('data/raw/product_category_name_translation.csv', header = true);
