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
