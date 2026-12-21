USE pharmacy;

-- Revenue by pharmacy and medicine category
SELECT pharmacy_name, category, SUM(sale_total) AS revenue
FROM sales_analytics
GROUP BY pharmacy_name, category
ORDER BY revenue DESC;

-- Daily sales and units sold
SELECT sale_date, COUNT(*) AS sale_lines, SUM(quantity) AS units, SUM(sale_total) AS revenue
FROM sales_analytics
GROUP BY sale_date
ORDER BY sale_date;

-- Prescription medicine sales by patient city
SELECT patient_city, SUM(quantity) AS units, SUM(sale_total) AS revenue
FROM sales_analytics
WHERE requires_prescription = TRUE
GROUP BY patient_city
ORDER BY revenue DESC;
