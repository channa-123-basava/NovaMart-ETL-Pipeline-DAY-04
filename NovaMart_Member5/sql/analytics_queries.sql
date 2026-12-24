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
