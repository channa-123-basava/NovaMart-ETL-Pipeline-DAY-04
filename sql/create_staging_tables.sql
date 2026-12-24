USE NovaMart_ETL_DB;
CREATE TABLE IF NOT EXISTS sales_staging (
 run_id VARCHAR(64) NOT NULL, order_id VARCHAR(40) NOT NULL,
 order_date DATE NOT NULL, customer_id VARCHAR(32) NOT NULL,
 product_id VARCHAR(32) NOT NULL, store_id VARCHAR(32) NOT NULL,
 quantity INT NOT NULL, unit_price DECIMAL(12,2) NOT NULL,
 discount DECIMAL(12,2) NOT NULL, gross_amount DECIMAL(14,2) NOT NULL,
 net_sales DECIMAL(14,2) NOT NULL, source_file VARCHAR(255) NOT NULL,
 PRIMARY KEY(run_id,order_id)
) ENGINE=InnoDB;
