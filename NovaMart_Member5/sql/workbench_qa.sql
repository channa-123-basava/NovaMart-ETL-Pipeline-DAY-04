-- Member 5 independent LIVE MYSQL reference QA. Run once in your already connected local Workbench.
-- Does not modify NovaMart_ETL_DB or any existing project schema.
-- This SQL-only test uses actual team CSV inputs; it does not execute Member 3's Python loader or Member 4's orchestration.
-- QA audit rows describe this isolated test only, NOT production pipeline runs.
CREATE DATABASE NovaMart_Member5_QA_20261224;
USE NovaMart_Member5_QA_20261224;

USE NovaMart_Member5_QA_20261224;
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

INSERT INTO customers (customer_id,customer_name,email,city,registration_date) VALUES
('CUS-001','Customer 001','customer001@example.com','Bengaluru','2024-01-12'),
('CUS-002','Customer 002','customer002@example.com','Hyderabad','2024-01-23'),
('CUS-003','Customer 003','customer003@example.com','Chennai','2024-02-03'),
('CUS-004','Customer 004','customer004@example.com','Vijayawada','2024-02-14'),
('CUS-005','Customer 005','customer005@example.com','Nellore','2024-02-25'),
('CUS-006','Customer 006','customer006@example.com','Visakhapatnam','2024-03-07'),
('CUS-007','Customer 007','customer007@example.com','Pune','2024-03-18'),
('CUS-008','Customer 008','customer008@example.com','Mumbai','2024-03-29'),
('CUS-009','Customer 009','customer009@example.com','Delhi','2024-04-09'),
('CUS-010','Customer 010','customer010@example.com','Jaipur','2024-04-20'),
('CUS-011','Customer 011','customer011@example.com','Kolkata','2024-05-01'),
('CUS-012','Customer 012','customer012@example.com','Bhubaneswar','2024-05-12'),
('CUS-013','Customer 013','customer013@example.com','Kochi','2024-05-23'),
('CUS-014','Customer 014','customer014@example.com','Coimbatore','2024-06-03'),
('CUS-015','Customer 015','customer015@example.com','Mysuru','2024-06-14'),
('CUS-016','Customer 016','customer016@example.com','Nagpur','2024-06-25'),
('CUS-017','Customer 017','customer017@example.com','Ahmedabad','2024-07-06'),
('CUS-018','Customer 018','customer018@example.com','Lucknow','2024-07-17'),
('CUS-019','Customer 019','customer019@example.com','Indore','2024-07-28'),
('CUS-020','Customer 020','customer020@example.com','Bhopal','2024-08-08'),
('CUS-021','Customer 021','customer021@example.com','Bengaluru','2024-08-19'),
('CUS-022','Customer 022','customer022@example.com','Hyderabad','2024-08-30'),
('CUS-023','Customer 023','customer023@example.com','Chennai','2024-09-10'),
('CUS-024','Customer 024','customer024@example.com','Vijayawada','2024-09-21'),
('CUS-025','Customer 025','customer025@example.com','Nellore','2024-10-02'),
('CUS-026','Customer 026','customer026@example.com','Visakhapatnam','2024-10-13'),
('CUS-027','Customer 027','customer027@example.com','Pune','2024-10-24'),
('CUS-028','Customer 028','customer028@example.com','Mumbai','2024-11-04'),
('CUS-029','Customer 029','customer029@example.com','Delhi','2024-11-15'),
('CUS-030','Customer 030','customer030@example.com','Jaipur','2024-11-26'),
('CUS-031','Customer 031','customer031@example.com','Kolkata','2024-12-07'),
('CUS-032','Customer 032','customer032@example.com','Bhubaneswar','2024-12-18'),
('CUS-033','Customer 033','customer033@example.com','Kochi','2024-12-29'),
('CUS-034','Customer 034','customer034@example.com','Coimbatore','2025-01-09'),
('CUS-035','Customer 035','customer035@example.com','Mysuru','2025-01-20'),
('CUS-036','Customer 036','customer036@example.com','Nagpur','2025-01-31'),
('CUS-037','Customer 037','customer037@example.com','Ahmedabad','2025-02-11'),
('CUS-038','Customer 038','customer038@example.com','Lucknow','2025-02-22'),
('CUS-039','Customer 039','customer039@example.com','Indore','2025-03-05'),
('CUS-040','Customer 040','customer040@example.com','Bhopal','2025-03-16'),
('CUS-041','Customer 041','customer041@example.com','Bengaluru','2025-03-27'),
('CUS-042','Customer 042','customer042@example.com','Hyderabad','2025-04-07'),
('CUS-043','Customer 043','customer043@example.com','Chennai','2025-04-18'),
('CUS-044','Customer 044','customer044@example.com','Vijayawada','2025-04-29'),
('CUS-045','Customer 045','customer045@example.com','Nellore','2025-05-10'),
('CUS-046','Customer 046','customer046@example.com','Visakhapatnam','2025-05-21'),
('CUS-047','Customer 047','customer047@example.com','Pune','2025-06-01'),
('CUS-048','Customer 048','customer048@example.com','Mumbai','2025-06-12'),
('CUS-049','Customer 049','customer049@example.com','Delhi','2025-06-23'),
('CUS-050','Customer 050','customer050@example.com','Jaipur','2025-07-04');

INSERT INTO products (product_id,product_name,category,standard_price,active_flag) VALUES
('PRD-001','Electronics Product 001','Electronics','499.00','Y'),
('PRD-002','Home Product 002','Home','799.00','Y'),
('PRD-003','Grocery Product 003','Grocery','1299.00','Y'),
('PRD-004','Clothing Product 004','Clothing','1599.00','Y'),
('PRD-005','Beauty Product 005','Beauty','2499.00','Y'),
('PRD-006','Sports Product 006','Sports','3499.00','Y'),
('PRD-007','Electronics Product 007','Electronics','599.00','Y'),
('PRD-008','Home Product 008','Home','999.00','Y'),
('PRD-009','Grocery Product 009','Grocery','499.00','Y'),
('PRD-010','Clothing Product 010','Clothing','799.00','Y'),
('PRD-011','Beauty Product 011','Beauty','1299.00','Y'),
('PRD-012','Sports Product 012','Sports','1599.00','Y'),
('PRD-013','Electronics Product 013','Electronics','2499.00','Y'),
('PRD-014','Home Product 014','Home','3499.00','Y'),
('PRD-015','Grocery Product 015','Grocery','599.00','Y'),
('PRD-016','Clothing Product 016','Clothing','999.00','Y'),
('PRD-017','Beauty Product 017','Beauty','499.00','Y'),
('PRD-018','Sports Product 018','Sports','799.00','Y'),
('PRD-019','Electronics Product 019','Electronics','1299.00','Y'),
('PRD-020','Home Product 020','Home','1599.00','Y'),
('PRD-021','Grocery Product 021','Grocery','2499.00','Y'),
('PRD-022','Clothing Product 022','Clothing','3499.00','Y'),
('PRD-023','Beauty Product 023','Beauty','599.00','Y'),
('PRD-024','Sports Product 024','Sports','999.00','Y'),
('PRD-025','Electronics Product 025','Electronics','499.00','Y'),
('PRD-026','Home Product 026','Home','799.00','Y'),
('PRD-027','Grocery Product 027','Grocery','1299.00','Y'),
('PRD-028','Clothing Product 028','Clothing','1599.00','Y'),
('PRD-029','Beauty Product 029','Beauty','2499.00','Y'),
('PRD-030','Sports Product 030','Sports','3499.00','Y'),
('PRD-031','Electronics Product 031','Electronics','599.00','Y'),
('PRD-032','Home Product 032','Home','999.00','Y'),
('PRD-033','Grocery Product 033','Grocery','499.00','Y'),
('PRD-034','Clothing Product 034','Clothing','799.00','Y'),
('PRD-035','Beauty Product 035','Beauty','1299.00','Y'),
('PRD-036','Sports Product 036','Sports','1599.00','Y'),
('PRD-037','Electronics Product 037','Electronics','2499.00','Y'),
('PRD-038','Home Product 038','Home','3499.00','Y'),
('PRD-039','Grocery Product 039','Grocery','599.00','Y'),
('PRD-040','Clothing Product 040','Clothing','999.00','Y'),
('PRD-041','Beauty Product 041','Beauty','499.00','Y'),
('PRD-042','Sports Product 042','Sports','799.00','Y'),
('PRD-043','Electronics Product 043','Electronics','1299.00','Y'),
('PRD-044','Home Product 044','Home','1599.00','Y'),
('PRD-045','Grocery Product 045','Grocery','2499.00','Y'),
('PRD-046','Clothing Product 046','Clothing','3499.00','Y'),
('PRD-047','Beauty Product 047','Beauty','599.00','Y'),
('PRD-048','Sports Product 048','Sports','999.00','Y'),
('PRD-049','Electronics Product 049','Electronics','499.00','Y'),
('PRD-050','Home Product 050','Home','799.00','N');

INSERT INTO stores (store_id,store_name,city,region) VALUES
('STR-001','NovaMart Chennai Store 01','Chennai','South'),
('STR-002','NovaMart Visakhapatnam Store 02','Visakhapatnam','South'),
('STR-003','NovaMart Delhi Store 03','Delhi','North'),
('STR-004','NovaMart Bhubaneswar Store 04','Bhubaneswar','East'),
('STR-005','NovaMart Mysuru Store 05','Mysuru','South'),
('STR-006','NovaMart Lucknow Store 06','Lucknow','North'),
('STR-007','NovaMart Bengaluru Store 07','Bengaluru','South'),
('STR-008','NovaMart Vijayawada Store 08','Vijayawada','South'),
('STR-009','NovaMart Pune Store 09','Pune','West'),
('STR-010','NovaMart Jaipur Store 10','Jaipur','North'),
('STR-011','NovaMart Kochi Store 11','Kochi','South'),
('STR-012','NovaMart Nagpur Store 12','Nagpur','West'),
('STR-013','NovaMart Indore Store 13','Indore','Central'),
('STR-014','NovaMart Hyderabad Store 14','Hyderabad','South'),
('STR-015','NovaMart Nellore Store 15','Nellore','South'),
('STR-016','NovaMart Mumbai Store 16','Mumbai','West'),
('STR-017','NovaMart Kolkata Store 17','Kolkata','East'),
('STR-018','NovaMart Coimbatore Store 18','Coimbatore','South'),
('STR-019','NovaMart Ahmedabad Store 19','Ahmedabad','West'),
('STR-020','NovaMart Bhopal Store 20','Bhopal','Central'),
('STR-021','NovaMart Chennai Store 21','Chennai','South'),
('STR-022','NovaMart Visakhapatnam Store 22','Visakhapatnam','South'),
('STR-023','NovaMart Delhi Store 23','Delhi','North'),
('STR-024','NovaMart Bhubaneswar Store 24','Bhubaneswar','East'),
('STR-025','NovaMart Mysuru Store 25','Mysuru','South'),
('STR-026','NovaMart Lucknow Store 26','Lucknow','North'),
('STR-027','NovaMart Bengaluru Store 27','Bengaluru','South'),
('STR-028','NovaMart Vijayawada Store 28','Vijayawada','South'),
('STR-029','NovaMart Pune Store 29','Pune','West'),
('STR-030','NovaMart Jaipur Store 30','Jaipur','North'),
('STR-031','NovaMart Kochi Store 31','Kochi','South'),
('STR-032','NovaMart Nagpur Store 32','Nagpur','West'),
('STR-033','NovaMart Indore Store 33','Indore','Central'),
('STR-034','NovaMart Hyderabad Store 34','Hyderabad','South'),
('STR-035','NovaMart Nellore Store 35','Nellore','South'),
('STR-036','NovaMart Mumbai Store 36','Mumbai','West'),
('STR-037','NovaMart Kolkata Store 37','Kolkata','East'),
('STR-038','NovaMart Coimbatore Store 38','Coimbatore','South'),
('STR-039','NovaMart Ahmedabad Store 39','Ahmedabad','West'),
('STR-040','NovaMart Bhopal Store 40','Bhopal','Central'),
('STR-041','NovaMart Chennai Store 41','Chennai','South'),
('STR-042','NovaMart Visakhapatnam Store 42','Visakhapatnam','South'),
('STR-043','NovaMart Delhi Store 43','Delhi','North'),
('STR-044','NovaMart Bhubaneswar Store 44','Bhubaneswar','East'),
('STR-045','NovaMart Mysuru Store 45','Mysuru','South'),
('STR-046','NovaMart Lucknow Store 46','Lucknow','North'),
('STR-047','NovaMart Bengaluru Store 47','Bengaluru','South'),
('STR-048','NovaMart Vijayawada Store 48','Vijayawada','South'),
('STR-049','NovaMart Pune Store 49','Pune','West'),
('STR-050','NovaMart Jaipur Store 50','Jaipur','North');

CREATE TEMPORARY TABLE qa_batch LIKE sales;

INSERT INTO qa_batch (order_id,order_date,customer_id,product_id,store_id,quantity,unit_price,discount,gross_amount,net_sales,run_id,source_file) VALUES
('ORD-0001','2026-12-01','CUS-001','PRD-003','STR-005','4','1363.95','272.79','5455.8','5183.01','M5QA-B1','sales_orders.csv'),
('ORD-0002','2026-12-02','CUS-002','PRD-006','STR-010','5','3499.0','1749.5','17495.0','15745.5','M5QA-B1','sales_orders.csv'),
('ORD-0003','2026-12-03','CUS-003','PRD-009','STR-015','5','523.95','261.98','2619.75','2357.77','M5QA-B1','sales_orders.csv'),
('ORD-0004','2026-12-04','CUS-004','PRD-012','STR-020','4','1678.95','335.79','6715.8','6380.01','M5QA-B1','sales_orders.csv'),
('ORD-0005','2026-12-05','CUS-005','PRD-015','STR-025','4','628.95','125.79','2515.8','2390.01','M5QA-B1','sales_orders.csv'),
('ORD-0006','2026-12-06','CUS-006','PRD-018','STR-030','2','838.95','0.0','1677.9','1677.9','M5QA-B1','sales_orders.csv'),
('ORD-0007','2026-12-07','CUS-007','PRD-021','STR-035','4','2374.05','0.0','9496.2','9496.2','M5QA-B1','sales_orders.csv'),
('ORD-0008','2026-12-08','CUS-008','PRD-024','STR-040','4','1048.95','0.0','4195.8','4195.8','M5QA-B1','sales_orders.csv'),
('ORD-0009','2026-12-09','CUS-009','PRD-027','STR-045','3','1234.05','0.0','3702.15','3702.15','M5QA-B1','sales_orders.csv'),
('ORD-0010','2026-12-10','CUS-010','PRD-030','STR-050','3','3324.05','997.22','9972.15','8974.93','M5QA-B1','sales_orders.csv'),
('ORD-0011','2026-12-11','CUS-011','PRD-033','STR-005','2','499.0','0.0','998.0','998.0','M5QA-B1','sales_orders.csv'),
('ORD-0012','2026-12-12','CUS-012','PRD-036','STR-010','4','1599.0','0.0','6396.0','6396.0','M5QA-B1','sales_orders.csv'),
('ORD-0013','2026-12-13','CUS-013','PRD-039','STR-015','4','569.05','0.0','2276.2','2276.2','M5QA-B1','sales_orders.csv'),
('ORD-0014','2026-12-14','CUS-014','PRD-042','STR-020','5','799.0','199.75','3995.0','3795.25','M5QA-B1','sales_orders.csv'),
('ORD-0015','2026-12-15','CUS-015','PRD-045','STR-025','2','2374.05','0.0','4748.1','4748.1','M5QA-B1','sales_orders.csv'),
('ORD-0016','2026-12-16','CUS-016','PRD-048','STR-030','2','999.0','0.0','1998.0','1998.0','M5QA-B1','sales_orders.csv'),
('ORD-0017','2026-12-17','CUS-017','PRD-002','STR-035','3','799.0','0.0','2397.0','2397.0','M5QA-B1','sales_orders.csv'),
('ORD-0018','2026-12-18','CUS-018','PRD-005','STR-040','3','2374.05','0.0','7122.15','7122.15','M5QA-B1','sales_orders.csv'),
('ORD-0019','2026-12-19','CUS-019','PRD-008','STR-045','5','949.05','237.26','4745.25','4507.99','M5QA-B1','sales_orders.csv'),
('ORD-0020','2026-12-20','CUS-020','PRD-011','STR-050','3','1363.95','204.59','4091.85','3887.26','M5QA-B1','sales_orders.csv'),
('ORD-0021','2026-12-01','CUS-021','PRD-014','STR-005','3','3324.05','0.0','9972.15','9972.15','M5QA-B1','sales_orders.csv'),
('ORD-0022','2026-12-02','CUS-022','PRD-017','STR-010','2','499.0','49.9','998.0','948.1','M5QA-B1','sales_orders.csv'),
('ORD-0023','2026-12-03','CUS-023','PRD-020','STR-015','2','1599.0','319.8','3198.0','2878.2','M5QA-B1','sales_orders.csv'),
('ORD-0024','2026-12-04','CUS-024','PRD-023','STR-020','4','628.95','125.79','2515.8','2390.01','M5QA-B1','sales_orders.csv'),
('ORD-0025','2026-12-05','CUS-025','PRD-026','STR-025','5','838.95','0.0','4194.75','4194.75','M5QA-B1','sales_orders.csv'),
('ORD-0026','2026-12-06','CUS-026','PRD-029','STR-030','3','2623.95','787.19','7871.85','7084.66','M5QA-B1','sales_orders.csv'),
('ORD-0027','2026-12-07','CUS-027','PRD-032','STR-035','2','1048.95','104.9','2097.9','1993.0','M5QA-B1','sales_orders.csv'),
('ORD-0028','2026-12-08','CUS-028','PRD-035','STR-040','3','1234.05','370.22','3702.15','3331.93','M5QA-B1','sales_orders.csv'),
('ORD-0029','2026-12-09','CUS-029','PRD-038','STR-045','3','3673.95','1102.19','11021.85','9919.66','M5QA-B1','sales_orders.csv'),
('ORD-0030','2026-12-10','CUS-030','PRD-041','STR-050','4','474.05','189.62','1896.2','1706.58','M5QA-B1','sales_orders.csv'),
('ORD-0031','2026-12-11','CUS-031','PRD-044','STR-005','1','1519.05','75.95','1519.05','1443.1','M5QA-B1','sales_orders.csv'),
('ORD-0032','2026-12-12','CUS-032','PRD-047','STR-010','3','628.95','0.0','1886.85','1886.85','M5QA-B1','sales_orders.csv'),
('ORD-0033','2026-12-13','CUS-033','PRD-001','STR-015','1','474.05','23.7','474.05','450.35','M5QA-B1','sales_orders.csv'),
('ORD-0034','2026-12-14','CUS-034','PRD-004','STR-020','2','1678.95','167.9','3357.9','3190.0','M5QA-B1','sales_orders.csv'),
('ORD-0035','2026-12-15','CUS-035','PRD-007','STR-025','3','599.0','179.7','1797.0','1617.3','M5QA-B1','sales_orders.csv'),
('ORD-0036','2026-12-16','CUS-036','PRD-010','STR-030','1','838.95','41.95','838.95','797.0','M5QA-B1','sales_orders.csv'),
('ORD-0037','2026-12-17','CUS-037','PRD-013','STR-035','3','2623.95','787.19','7871.85','7084.66','M5QA-B1','sales_orders.csv'),
('ORD-0038','2026-12-18','CUS-038','PRD-016','STR-040','2','1048.95','209.79','2097.9','1888.11','M5QA-B1','sales_orders.csv');


SET @run_id='M5QA-B1';
SET @started=NOW(6);
START TRANSACTION;
SELECT COUNT(*) INTO @valid FROM qa_batch;
SELECT COUNT(*) INTO @existing FROM qa_batch b JOIN sales s ON b.order_id=s.order_id;
INSERT INTO sales (order_id,order_date,customer_id,product_id,store_id,quantity,unit_price,discount,gross_amount,net_sales,run_id,source_file)
SELECT b.order_id,b.order_date,b.customer_id,b.product_id,b.store_id,b.quantity,b.unit_price,b.discount,b.gross_amount,b.net_sales,@run_id,b.source_file FROM qa_batch b LEFT JOIN sales s ON b.order_id=s.order_id
WHERE s.order_id IS NULL;
SET @inserted=ROW_COUNT();
INSERT INTO rejected_records (run_id,source_file,source_row_number,order_id,rejection_reason,raw_record) VALUES
('M5QA-B1','sales_orders.csv','40',NULL,'Missing order_id','{"order_id": "", "order_date": "2026-12-10", "customer_id": "CUS-039", "product_id": "PRD-001", "quantity": "1", "unit_price": "499.0", "discount": "0.0", "store_id": "STR-001", "rejection_reason": "Missing order_id"}'),
('M5QA-B1','sales_orders.csv','41','ORD-0040','Quantity must be numeric','{"order_id": "ORD-0040", "order_date": "2026-12-10", "customer_id": "CUS-040", "product_id": "PRD-002", "quantity": "three", "unit_price": "799.0", "discount": "0.0", "store_id": "STR-002", "rejection_reason": "Quantity must be numeric"}'),
('M5QA-B1','sales_orders.csv','42','ORD-0041','Quantity must be positive','{"order_id": "ORD-0041", "order_date": "2026-12-10", "customer_id": "CUS-041", "product_id": "PRD-003", "quantity": "0", "unit_price": "1299.0", "discount": "0.0", "store_id": "STR-003", "rejection_reason": "Quantity must be positive"}'),
('M5QA-B1','sales_orders.csv','43','ORD-0042','Quantity must be positive; Discount exceeds gross amount','{"order_id": "ORD-0042", "order_date": "2026-12-10", "customer_id": "CUS-042", "product_id": "PRD-004", "quantity": "-2", "unit_price": "1599.0", "discount": "0.0", "store_id": "STR-004", "rejection_reason": "Quantity must be positive; Discount exceeds gross amount"}'),
('M5QA-B1','sales_orders.csv','44','ORD-0043','Unit price must be greater than zero','{"order_id": "ORD-0043", "order_date": "2026-12-10", "customer_id": "CUS-043", "product_id": "PRD-005", "quantity": "1", "unit_price": "0.0", "discount": "0.0", "store_id": "STR-005", "rejection_reason": "Unit price must be greater than zero"}'),
('M5QA-B1','sales_orders.csv','45','ORD-0044','Discount cannot be negative','{"order_id": "ORD-0044", "order_date": "2026-12-10", "customer_id": "CUS-044", "product_id": "PRD-006", "quantity": "1", "unit_price": "3499.0", "discount": "-10.0", "store_id": "STR-006", "rejection_reason": "Discount cannot be negative"}'),
('M5QA-B1','sales_orders.csv','46','ORD-0045','Discount exceeds gross amount','{"order_id": "ORD-0045", "order_date": "2026-12-10", "customer_id": "CUS-045", "product_id": "PRD-007", "quantity": "1", "unit_price": "599.0", "discount": "600.0", "store_id": "STR-007", "rejection_reason": "Discount exceeds gross amount"}'),
('M5QA-B1','sales_orders.csv','47','ORD-0046','Invalid order_date','{"order_id": "ORD-0046", "order_date": "2026-02-30", "customer_id": "CUS-046", "product_id": "PRD-008", "quantity": "1", "unit_price": "999.0", "discount": "0.0", "store_id": "STR-008", "rejection_reason": "Invalid order_date"}'),
('M5QA-B1','sales_orders.csv','48','ORD-0047','Unknown customer_id','{"order_id": "ORD-0047", "order_date": "2026-12-10", "customer_id": "CUS-999", "product_id": "PRD-009", "quantity": "1", "unit_price": "499.0", "discount": "0.0", "store_id": "STR-009", "rejection_reason": "Unknown customer_id"}'),
('M5QA-B1','sales_orders.csv','49','ORD-0048','Unknown product_id','{"order_id": "ORD-0048", "order_date": "2026-12-10", "customer_id": "CUS-048", "product_id": "PRD-999", "quantity": "1", "unit_price": "799.0", "discount": "0.0", "store_id": "STR-010", "rejection_reason": "Unknown product_id"}'),
('M5QA-B1','sales_orders.csv','50','ORD-0049','Unknown store_id','{"order_id": "ORD-0049", "order_date": "2026-12-10", "customer_id": "CUS-049", "product_id": "PRD-010", "quantity": "1", "unit_price": "1299.0", "discount": "0.0", "store_id": "STR-999", "rejection_reason": "Unknown store_id"}'),
('M5QA-B1','sales_orders.csv','51','ORD-0050','Inactive product','{"order_id": "ORD-0050", "order_date": "2026-12-10", "customer_id": "CUS-050", "product_id": "PRD-050", "quantity": "1", "unit_price": "999.0", "discount": "0.0", "store_id": "STR-050", "rejection_reason": "Inactive product"}');

SELECT COUNT(*) INTO @rejected FROM rejected_records WHERE run_id=@run_id;
SET @finished=NOW(6);
INSERT INTO etl_run_log(run_id,batch_name,start_time,end_time,duration_seconds,status,source_row_count,valid_row_count,rejected_row_count,loaded_row_count,inserted_count,updated_count,skipped_duplicate_count,error_details)
VALUES (@run_id,'sales_orders.csv',@started,@finished,TIMESTAMPDIFF(MICROSECOND,@started,@finished)/1000000,
CASE WHEN @rejected>0 THEN 'partial_success' ELSE 'success' END,50,@valid,@rejected,@inserted,@inserted,0,@existing,NULL);
COMMIT;
SELECT @run_id AS qa_run,50 AS source_rows,@valid AS accepted,@rejected AS rejected,
@inserted AS inserted,@existing AS skipped,(SELECT COUNT(*) FROM sales) AS warehouse_orders,
(SELECT ROUND(SUM(net_sales),2) FROM sales) AS warehouse_net_sales;


SET @run_id='M5QA-RERUN';
SET @started=NOW(6);
START TRANSACTION;
SELECT COUNT(*) INTO @valid FROM qa_batch;
SELECT COUNT(*) INTO @existing FROM qa_batch b JOIN sales s ON b.order_id=s.order_id;
INSERT INTO sales (order_id,order_date,customer_id,product_id,store_id,quantity,unit_price,discount,gross_amount,net_sales,run_id,source_file)
SELECT b.order_id,b.order_date,b.customer_id,b.product_id,b.store_id,b.quantity,b.unit_price,b.discount,b.gross_amount,b.net_sales,@run_id,b.source_file FROM qa_batch b LEFT JOIN sales s ON b.order_id=s.order_id
WHERE s.order_id IS NULL;
SET @inserted=ROW_COUNT();
INSERT INTO rejected_records (run_id,source_file,source_row_number,order_id,rejection_reason,raw_record) VALUES
('M5QA-RERUN','sales_orders.csv','40',NULL,'Missing order_id','{"order_id": "", "order_date": "2026-12-10", "customer_id": "CUS-039", "product_id": "PRD-001", "quantity": "1", "unit_price": "499.0", "discount": "0.0", "store_id": "STR-001", "rejection_reason": "Missing order_id"}'),
('M5QA-RERUN','sales_orders.csv','41','ORD-0040','Quantity must be numeric','{"order_id": "ORD-0040", "order_date": "2026-12-10", "customer_id": "CUS-040", "product_id": "PRD-002", "quantity": "three", "unit_price": "799.0", "discount": "0.0", "store_id": "STR-002", "rejection_reason": "Quantity must be numeric"}'),
('M5QA-RERUN','sales_orders.csv','42','ORD-0041','Quantity must be positive','{"order_id": "ORD-0041", "order_date": "2026-12-10", "customer_id": "CUS-041", "product_id": "PRD-003", "quantity": "0", "unit_price": "1299.0", "discount": "0.0", "store_id": "STR-003", "rejection_reason": "Quantity must be positive"}'),
('M5QA-RERUN','sales_orders.csv','43','ORD-0042','Quantity must be positive; Discount exceeds gross amount','{"order_id": "ORD-0042", "order_date": "2026-12-10", "customer_id": "CUS-042", "product_id": "PRD-004", "quantity": "-2", "unit_price": "1599.0", "discount": "0.0", "store_id": "STR-004", "rejection_reason": "Quantity must be positive; Discount exceeds gross amount"}'),
('M5QA-RERUN','sales_orders.csv','44','ORD-0043','Unit price must be greater than zero','{"order_id": "ORD-0043", "order_date": "2026-12-10", "customer_id": "CUS-043", "product_id": "PRD-005", "quantity": "1", "unit_price": "0.0", "discount": "0.0", "store_id": "STR-005", "rejection_reason": "Unit price must be greater than zero"}'),
('M5QA-RERUN','sales_orders.csv','45','ORD-0044','Discount cannot be negative','{"order_id": "ORD-0044", "order_date": "2026-12-10", "customer_id": "CUS-044", "product_id": "PRD-006", "quantity": "1", "unit_price": "3499.0", "discount": "-10.0", "store_id": "STR-006", "rejection_reason": "Discount cannot be negative"}'),
('M5QA-RERUN','sales_orders.csv','46','ORD-0045','Discount exceeds gross amount','{"order_id": "ORD-0045", "order_date": "2026-12-10", "customer_id": "CUS-045", "product_id": "PRD-007", "quantity": "1", "unit_price": "599.0", "discount": "600.0", "store_id": "STR-007", "rejection_reason": "Discount exceeds gross amount"}'),
('M5QA-RERUN','sales_orders.csv','47','ORD-0046','Invalid order_date','{"order_id": "ORD-0046", "order_date": "2026-02-30", "customer_id": "CUS-046", "product_id": "PRD-008", "quantity": "1", "unit_price": "999.0", "discount": "0.0", "store_id": "STR-008", "rejection_reason": "Invalid order_date"}'),
('M5QA-RERUN','sales_orders.csv','48','ORD-0047','Unknown customer_id','{"order_id": "ORD-0047", "order_date": "2026-12-10", "customer_id": "CUS-999", "product_id": "PRD-009", "quantity": "1", "unit_price": "499.0", "discount": "0.0", "store_id": "STR-009", "rejection_reason": "Unknown customer_id"}'),
('M5QA-RERUN','sales_orders.csv','49','ORD-0048','Unknown product_id','{"order_id": "ORD-0048", "order_date": "2026-12-10", "customer_id": "CUS-048", "product_id": "PRD-999", "quantity": "1", "unit_price": "799.0", "discount": "0.0", "store_id": "STR-010", "rejection_reason": "Unknown product_id"}'),
('M5QA-RERUN','sales_orders.csv','50','ORD-0049','Unknown store_id','{"order_id": "ORD-0049", "order_date": "2026-12-10", "customer_id": "CUS-049", "product_id": "PRD-010", "quantity": "1", "unit_price": "1299.0", "discount": "0.0", "store_id": "STR-999", "rejection_reason": "Unknown store_id"}'),
('M5QA-RERUN','sales_orders.csv','51','ORD-0050','Inactive product','{"order_id": "ORD-0050", "order_date": "2026-12-10", "customer_id": "CUS-050", "product_id": "PRD-050", "quantity": "1", "unit_price": "999.0", "discount": "0.0", "store_id": "STR-050", "rejection_reason": "Inactive product"}');

SELECT COUNT(*) INTO @rejected FROM rejected_records WHERE run_id=@run_id;
SET @finished=NOW(6);
INSERT INTO etl_run_log(run_id,batch_name,start_time,end_time,duration_seconds,status,source_row_count,valid_row_count,rejected_row_count,loaded_row_count,inserted_count,updated_count,skipped_duplicate_count,error_details)
VALUES (@run_id,'sales_orders.csv',@started,@finished,TIMESTAMPDIFF(MICROSECOND,@started,@finished)/1000000,
CASE WHEN @rejected>0 THEN 'partial_success' ELSE 'success' END,50,@valid,@rejected,@inserted,@inserted,0,@existing,NULL);
COMMIT;
SELECT @run_id AS qa_run,50 AS source_rows,@valid AS accepted,@rejected AS rejected,
@inserted AS inserted,@existing AS skipped,(SELECT COUNT(*) FROM sales) AS warehouse_orders,
(SELECT ROUND(SUM(net_sales),2) FROM sales) AS warehouse_net_sales;

DELETE FROM qa_batch;

INSERT INTO qa_batch (order_id,order_date,customer_id,product_id,store_id,quantity,unit_price,discount,gross_amount,net_sales,run_id,source_file) VALUES
('ORD-0001','2026-12-01','CUS-001','PRD-003','STR-005','4','1363.95','272.79','5455.8','5183.01','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0002','2026-12-02','CUS-002','PRD-006','STR-010','5','3499.0','1749.5','17495.0','15745.5','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0003','2026-12-03','CUS-003','PRD-009','STR-015','5','523.95','261.98','2619.75','2357.77','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0004','2026-12-04','CUS-004','PRD-012','STR-020','4','1678.95','335.79','6715.8','6380.01','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0005','2026-12-05','CUS-005','PRD-015','STR-025','4','628.95','125.79','2515.8','2390.01','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0006','2026-12-06','CUS-006','PRD-018','STR-030','2','838.95','0.0','1677.9','1677.9','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0007','2026-12-07','CUS-007','PRD-021','STR-035','4','2374.05','0.0','9496.2','9496.2','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0008','2026-12-08','CUS-008','PRD-024','STR-040','4','1048.95','0.0','4195.8','4195.8','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0009','2026-12-09','CUS-009','PRD-027','STR-045','3','1234.05','0.0','3702.15','3702.15','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0010','2026-12-10','CUS-010','PRD-030','STR-050','3','3324.05','997.22','9972.15','8974.93','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0051','2026-12-21','CUS-001','PRD-004','STR-007','1','1599.0','0.0','1599.0','1599.0','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0052','2026-12-22','CUS-002','PRD-006','STR-014','1','3673.95','0.0','3673.95','3673.95','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0053','2026-12-23','CUS-003','PRD-008','STR-021','4','1048.95','0.0','4195.8','4195.8','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0054','2026-12-24','CUS-004','PRD-010','STR-028','3','759.05','0.0','2277.15','2277.15','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0055','2026-12-25','CUS-005','PRD-012','STR-035','2','1519.05','151.91','3038.1','2886.19','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0056','2026-12-26','CUS-006','PRD-014','STR-042','2','3499.0','699.8','6998.0','6298.2','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0057','2026-12-27','CUS-007','PRD-016','STR-049','4','1048.95','0.0','4195.8','4195.8','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0058','2026-12-28','CUS-008','PRD-018','STR-006','1','838.95','83.9','838.95','755.05','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0059','2026-12-29','CUS-009','PRD-020','STR-013','3','1678.95','251.84','5036.85','4785.01','M5QA-B2','sales_orders_batch2.csv'),
('ORD-0060','2026-12-30','CUS-010','PRD-022','STR-020','1','3499.0','349.9','3499.0','3149.1','M5QA-B2','sales_orders_batch2.csv');


SET @run_id='M5QA-B2';
SET @started=NOW(6);
START TRANSACTION;
SELECT COUNT(*) INTO @valid FROM qa_batch;
SELECT COUNT(*) INTO @existing FROM qa_batch b JOIN sales s ON b.order_id=s.order_id;
INSERT INTO sales (order_id,order_date,customer_id,product_id,store_id,quantity,unit_price,discount,gross_amount,net_sales,run_id,source_file)
SELECT b.order_id,b.order_date,b.customer_id,b.product_id,b.store_id,b.quantity,b.unit_price,b.discount,b.gross_amount,b.net_sales,@run_id,b.source_file FROM qa_batch b LEFT JOIN sales s ON b.order_id=s.order_id
WHERE s.order_id IS NULL;
SET @inserted=ROW_COUNT();

SELECT COUNT(*) INTO @rejected FROM rejected_records WHERE run_id=@run_id;
SET @finished=NOW(6);
INSERT INTO etl_run_log(run_id,batch_name,start_time,end_time,duration_seconds,status,source_row_count,valid_row_count,rejected_row_count,loaded_row_count,inserted_count,updated_count,skipped_duplicate_count,error_details)
VALUES (@run_id,'sales_orders_batch2.csv',@started,@finished,TIMESTAMPDIFF(MICROSECOND,@started,@finished)/1000000,
CASE WHEN @rejected>0 THEN 'partial_success' ELSE 'success' END,20,@valid,@rejected,@inserted,@inserted,0,@existing,NULL);
COMMIT;
SELECT @run_id AS qa_run,20 AS source_rows,@valid AS accepted,@rejected AS rejected,
@inserted AS inserted,@existing AS skipped,(SELECT COUNT(*) FROM sales) AS warehouse_orders,
(SELECT ROUND(SUM(net_sales),2) FROM sales) AS warehouse_net_sales;


-- Final expected-result comparison; all checks should say PASS.
SELECT 'Warehouse unique orders' AS qa_check, COUNT(*) AS actual, 48 AS expected,
CASE WHEN COUNT(*)=48 THEN 'PASS' ELSE 'FAIL' END AS outcome FROM sales
UNION ALL
SELECT 'Warehouse net sales', ROUND(SUM(net_sales),2), 194820.89,
CASE WHEN ROUND(SUM(net_sales),2)=194820.89 THEN 'PASS' ELSE 'FAIL' END FROM sales
UNION ALL
SELECT 'Source = valid + rejected', SUM(source_row_count<>valid_row_count+rejected_row_count),0,
CASE WHEN SUM(source_row_count<>valid_row_count+rejected_row_count)=0 THEN 'PASS' ELSE 'FAIL' END FROM etl_run_log
UNION ALL
SELECT 'Valid = inserted + updated + skipped', SUM(valid_row_count<>inserted_count+updated_count+skipped_duplicate_count),0,
CASE WHEN SUM(valid_row_count<>inserted_count+updated_count+skipped_duplicate_count)=0 THEN 'PASS' ELSE 'FAIL' END FROM etl_run_log;
-- Ten required queries: Q01 and Q08 scoped to initial batch; all other queries as labeled.
SET @run_id='M5QA-B1';

-- NovaMart Day 04 | Member 5 | MySQL 8
-- In MySQL Workbench, set the actual completed run identifier:
-- SET @run_id = 'paste_actual_run_id_here';
-- The Python runner sets @run_id automatically.
-- Q01 Orders and net sales attributable to selected run
SELECT COUNT(*) AS total_orders, ROUND(COALESCE(SUM(net_sales),0),2) AS total_net_sales
FROM sales WHERE run_id = @run_id;
-- Q02 Daily net sales (current warehouse)
SELECT order_date, COUNT(*) AS orders, ROUND(SUM(net_sales),2) AS net_sales
FROM sales GROUP BY order_date ORDER BY order_date;
-- Q03 Sales by store and region
SELECT st.store_id, st.store_name, st.region, COUNT(*) AS orders, ROUND(SUM(s.net_sales),2) AS net_sales
FROM sales s JOIN stores st ON s.store_id=st.store_id
GROUP BY st.store_id, st.store_name, st.region ORDER BY net_sales DESC, st.store_id;
-- Q04 Sales by product category
SELECT p.category, COUNT(*) AS orders, ROUND(SUM(s.net_sales),2) AS net_sales
FROM sales s JOIN products p ON s.product_id=p.product_id
GROUP BY p.category ORDER BY net_sales DESC, p.category;
-- Q05 Top five products by net sales
SELECT p.product_id,p.product_name,COUNT(*) AS orders,ROUND(SUM(s.net_sales),2) AS net_sales
FROM sales s JOIN products p ON s.product_id=p.product_id
GROUP BY p.product_id,p.product_name ORDER BY net_sales DESC,p.product_id LIMIT 5;
-- Q06 Missing customer/product/store references
SELECT s.order_id,s.customer_id,s.product_id,s.store_id
FROM sales s LEFT JOIN customers c ON s.customer_id=c.customer_id
LEFT JOIN products p ON s.product_id=p.product_id
LEFT JOIN stores st ON s.store_id=st.store_id
WHERE c.customer_id IS NULL OR p.product_id IS NULL OR st.store_id IS NULL;
-- Q07 Duplicate orders in target
SELECT order_id,COUNT(*) AS occurrences FROM sales
GROUP BY order_id HAVING COUNT(*)>1;
-- Q08 Rejected records by rejection reason for selected run
SELECT rejection_reason,COUNT(*) AS rejected_count FROM rejected_records
WHERE run_id=@run_id GROUP BY rejection_reason ORDER BY rejected_count DESC,rejection_reason;
-- Q09 Pipeline runs by status
SELECT status,COUNT(*) AS run_count FROM etl_run_log GROUP BY status ORDER BY status;
-- Q10 Source, valid, rejected, loaded and disposition counts per run
SELECT run_id,status,source_row_count,valid_row_count,rejected_row_count,
loaded_row_count,inserted_count,updated_count,skipped_duplicate_count
FROM etl_run_log ORDER BY run_id;

-- All issue counts should equal zero.
-- P01 Orphan foreign references
SELECT COUNT(*) AS issues FROM sales s
LEFT JOIN customers c ON s.customer_id=c.customer_id
LEFT JOIN products p ON s.product_id=p.product_id
LEFT JOIN stores st ON s.store_id=st.store_id
WHERE c.customer_id IS NULL OR p.product_id IS NULL OR st.store_id IS NULL;
-- P02 Invalid or missing quantity
SELECT COUNT(*) AS issues FROM sales WHERE quantity IS NULL OR quantity<=0 OR quantity<>FLOOR(quantity);
-- P03 Invalid or inconsistent money
SELECT COUNT(*) AS issues FROM sales WHERE unit_price IS NULL OR unit_price<=0 OR discount IS NULL
OR discount<0 OR gross_amount IS NULL OR net_sales IS NULL OR discount>gross_amount
OR gross_amount<0 OR net_sales<0 OR ABS(gross_amount-quantity*unit_price)>0.005
OR ABS(net_sales-(gross_amount-discount))>0.005;
-- P04 Duplicate order IDs
SELECT COUNT(*) AS issues FROM (SELECT order_id FROM sales GROUP BY order_id HAVING COUNT(*)>1) d;
-- P05 Missing business keys
SELECT COUNT(*) AS issues FROM sales WHERE order_id IS NULL OR TRIM(order_id)='';
