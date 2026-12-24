USE NovaMart_ETL_DB;
CREATE TABLE IF NOT EXISTS customers (
 customer_id VARCHAR(32) PRIMARY KEY, customer_name VARCHAR(150) NOT NULL,
 email VARCHAR(255) NOT NULL, city VARCHAR(100) NOT NULL, registration_date DATE NOT NULL
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS products (
 product_id VARCHAR(32) PRIMARY KEY, product_name VARCHAR(200) NOT NULL,
 category VARCHAR(100) NOT NULL, standard_price DECIMAL(12,2) NOT NULL,
 active_flag CHAR(1) NOT NULL, CHECK (standard_price > 0), CHECK (active_flag IN ('Y','N'))
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS stores (
 store_id VARCHAR(32) PRIMARY KEY, store_name VARCHAR(200) NOT NULL,
 city VARCHAR(100) NOT NULL, region VARCHAR(100) NOT NULL
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS etl_run_log (
 run_id VARCHAR(64) PRIMARY KEY, batch_name VARCHAR(150) NOT NULL,
 start_time DATETIME(6) NOT NULL, end_time DATETIME(6) NULL,
 duration_seconds DECIMAL(14,3) NULL,
 status ENUM('running','success','partial_success','failed') NOT NULL,
 source_row_count INT UNSIGNED NOT NULL DEFAULT 0,
 valid_row_count INT UNSIGNED NOT NULL DEFAULT 0,
 rejected_row_count INT UNSIGNED NOT NULL DEFAULT 0,
 loaded_row_count INT UNSIGNED NOT NULL DEFAULT 0,
 inserted_count INT UNSIGNED NOT NULL DEFAULT 0,
 updated_count INT UNSIGNED NOT NULL DEFAULT 0,
 skipped_duplicate_count INT UNSIGNED NOT NULL DEFAULT 0,
 error_details TEXT NULL
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS sales (
 order_id VARCHAR(40) PRIMARY KEY, order_date DATE NOT NULL,
 customer_id VARCHAR(32) NOT NULL, product_id VARCHAR(32) NOT NULL,
 store_id VARCHAR(32) NOT NULL, quantity INT NOT NULL,
 unit_price DECIMAL(12,2) NOT NULL, discount DECIMAL(12,2) NOT NULL,
 gross_amount DECIMAL(14,2) NOT NULL, net_sales DECIMAL(14,2) NOT NULL,
 run_id VARCHAR(64) NOT NULL, source_file VARCHAR(255) NOT NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT fk_sale_customer FOREIGN KEY(customer_id) REFERENCES customers(customer_id),
 CONSTRAINT fk_sale_product FOREIGN KEY(product_id) REFERENCES products(product_id),
 CONSTRAINT fk_sale_store FOREIGN KEY(store_id) REFERENCES stores(store_id),
 CHECK(quantity > 0), CHECK(unit_price > 0), CHECK(discount >= 0),
 CHECK(gross_amount = quantity * unit_price), CHECK(net_sales = gross_amount - discount),
 CHECK(net_sales >= 0), INDEX idx_sales_date(order_date), INDEX idx_sales_run(run_id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS rejected_records (
 rejection_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 run_id VARCHAR(64) NOT NULL, source_file VARCHAR(255) NOT NULL,
 source_row_number INT UNSIGNED NOT NULL, order_id VARCHAR(255) NULL,
 rejection_reason TEXT NOT NULL, raw_record JSON NOT NULL,
 UNIQUE KEY uq_reject_run_row(run_id,source_file,source_row_number)
) ENGINE=InnoDB;
