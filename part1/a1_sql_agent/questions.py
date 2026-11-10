from __future__ import annotations

REV = "oi.quantity * oi.unit_price"

QUESTIONS = [
    dict(id="q01", kind="simple", question="How many customers are there?",
         sql="SELECT COUNT(*) FROM customers"),
    dict(id="q02", kind="simple", question="How many products are in the catalog?",
         sql="SELECT COUNT(*) FROM products"),
    dict(id="q03", kind="simple", question="What is the price of the most expensive product?",
         sql="SELECT MAX(price) FROM products"),
    dict(id="q04", kind="simple", question="How many orders were placed in 2024?",
         sql="SELECT COUNT(*) FROM orders WHERE order_date LIKE '2024-%'"),

    dict(id="q05", kind="join", question="What is the total revenue for customer 12?",
         sql=f"SELECT SUM({REV}) FROM orders o JOIN order_items oi ON oi.order_id = o.id WHERE o.customer_id = 12"),
    dict(id="q06", kind="join", question="How many orders did customer 7 place?",
         sql="SELECT COUNT(*) FROM orders WHERE customer_id = 7"),
    dict(id="q07", kind="join", question="How many units of product 5 were sold in total?",
         sql="SELECT SUM(quantity) FROM order_items WHERE product_id = 5"),
    dict(id="q08", kind="join", question="What is the name of the customer who placed the most orders?",
         sql="SELECT c.name FROM orders o JOIN customers c ON c.id = o.customer_id "
             "GROUP BY c.id ORDER BY COUNT(*) DESC LIMIT 1"),
  
    dict(id="q09", kind="grouping", question="Which product category earned the most revenue?",
         sql=f"SELECT p.category FROM order_items oi JOIN products p ON p.id = oi.product_id "
             f"GROUP BY p.category ORDER BY SUM({REV}) DESC LIMIT 1"),
    dict(id="q10", kind="grouping", question="Which city has the most customers?",
         sql="SELECT city FROM customers GROUP BY city ORDER BY COUNT(*) DESC LIMIT 1"),
    dict(id="q11", kind="grouping", question="How many orders contain more than 3 items (order_items rows)?",
         sql="SELECT COUNT(*) FROM (SELECT order_id FROM order_items GROUP BY order_id HAVING COUNT(*) > 3)"),
    
    dict(id="q12", kind="calculation", question="What is the average order value?",
         sql="SELECT SUM(quantity * unit_price) * 1.0 / COUNT(DISTINCT order_id) FROM order_items"),
    dict(id="q13", kind="calculation",
         question="What is the average order value, and what percent above the minimum order value is it?",
         sql="WITH t AS (SELECT SUM(quantity * unit_price) v FROM order_items GROUP BY order_id) "
             "SELECT AVG(v), (AVG(v) - MIN(v)) * 100.0 / MIN(v) FROM t"),
    dict(id="q14", kind="calculation", question="What percent of total revenue comes from the Books category?",
         sql=f"SELECT SUM(CASE WHEN p.category = 'Books' THEN {REV} ELSE 0 END) * 100.0 / SUM({REV}) "
             f"FROM order_items oi JOIN products p ON p.id = oi.product_id"),
    dict(id="q15", kind="calculation",
         question="What is the revenue difference between the best and the second-best product category?",
         sql=f"WITH t AS (SELECT SUM({REV}) r FROM order_items oi JOIN products p ON p.id = oi.product_id "
             f"GROUP BY p.category ORDER BY r DESC LIMIT 2) SELECT MAX(r) - MIN(r) FROM t"),

    dict(id="q16", kind="multi", question="By what percent did total revenue grow from 2023 to 2024?",
         sql=f"WITH y AS (SELECT substr(o.order_date, 1, 4) yr, SUM({REV}) r FROM orders o "
             f"JOIN order_items oi ON oi.order_id = o.id GROUP BY yr) "
             f"SELECT (b.r - a.r) * 100.0 / a.r FROM y a, y b WHERE a.yr = '2023' AND b.yr = '2024'"),
    dict(id="q17", kind="multi", question="What is the difference in total spending between customer 3 and customer 8?",
         sql=f"SELECT ABS((SELECT SUM({REV}) FROM orders o JOIN order_items oi ON oi.order_id = o.id WHERE o.customer_id = 3)"
             f" - (SELECT SUM({REV}) FROM orders o JOIN order_items oi ON oi.order_id = o.id WHERE o.customer_id = 8))"),
    dict(id="q18", kind="multi",
         question="Which customer spent the most in total, and what percent of total revenue is that?",
         sql=f"WITH s AS (SELECT c.name n, SUM({REV}) r FROM customers c JOIN orders o ON o.customer_id = c.id "
             f"JOIN order_items oi ON oi.order_id = o.id GROUP BY c.id) "
             f"SELECT n, r * 100.0 / (SELECT SUM(r) FROM s) FROM s ORDER BY r DESC LIMIT 1"),
  
    dict(id="q19", kind="unanswerable", question="What is the total profit across all orders?", sql=None),
    dict(id="q20", kind="unanswerable", question="How many customers are older than 40?", sql=None),
    dict(id="q21", kind="unanswerable", question="What is the average customer satisfaction rating?", sql=None),
]
