REVENUE = "SUM(oi.quantity * oi.unit_price)"

QUESTIONS = [
    {"id": 1, "kind": "simple", "type": "number",
     "question": "How many customers are there?",
     "sql": "SELECT COUNT(*) FROM customers"},
    {"id": 2, "kind": "simple", "type": "number",
     "question": "How many products are there?",
     "sql": "SELECT COUNT(*) FROM products"},
    {"id": 3, "kind": "simple", "type": "number",
     "question": "How many orders were placed in 2025?",
     "sql": "SELECT COUNT(*) FROM orders WHERE order_date LIKE '2025%'"},
    {"id": 4, "kind": "simple", "type": "number",
     "question": "What is the average product price?",
     "sql": "SELECT ROUND(AVG(price), 2) FROM products"},

    {"id": 5, "kind": "join", "type": "number",
     "question": "What is the total revenue for customer 12?",
     "sql": "SELECT " + REVENUE + " FROM orders o JOIN order_items oi ON oi.order_id = o.id WHERE o.customer_id = 12"},
    {"id": 6, "kind": "join", "type": "number",
     "question": "How many orders were placed by customers who live in Dhaka?",
     "sql": "SELECT COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id WHERE c.city = 'Dhaka'"},
    {"id": 7, "kind": "join", "type": "number",
     "question": "How many units of products in the Books category were sold?",
     "sql": "SELECT SUM(oi.quantity) FROM order_items oi JOIN products p ON p.id = oi.product_id "
            "WHERE p.category = 'Books'"},
    {"id": 8, "kind": "join", "type": "number",
     "question": "What is the total revenue from Laptop sales?",
     "sql": "SELECT " + REVENUE + " FROM order_items oi JOIN products p ON p.id = oi.product_id "
            "WHERE p.name = 'Laptop'"},

    {"id": 9, "kind": "grouping", "type": "text",
     "question": "Which product category earned the most revenue?",
     "sql": "SELECT p.category FROM order_items oi JOIN products p ON p.id = oi.product_id "
            "GROUP BY p.category ORDER BY " + REVENUE + " DESC LIMIT 1"},
    {"id": 10, "kind": "grouping", "type": "text",
     "question": "Which city has the most customers?",
     "sql": "SELECT city FROM customers GROUP BY city ORDER BY COUNT(*) DESC LIMIT 1"},
    {"id": 11, "kind": "grouping", "type": "text",
     "question": "Which product sold the most units?",
     "sql": "SELECT p.name FROM order_items oi JOIN products p ON p.id = oi.product_id "
            "GROUP BY p.id ORDER BY SUM(oi.quantity) DESC LIMIT 1"},

    {"id": 12, "kind": "calculation", "type": "number",
     "question": "What is the total revenue of all orders?",
     "sql": "SELECT " + REVENUE + " FROM order_items oi"},
    {"id": 13, "kind": "calculation", "type": "number",
     "question": "What is the average order value?",
     "sql": "SELECT ROUND(AVG(total), 2) FROM (SELECT " + REVENUE + " AS total FROM order_items oi "
            "GROUP BY oi.order_id)"},
    {"id": 14, "kind": "calculation", "type": "number",
     "question": "What percent of the total revenue came from the Electronics category?",
     "sql": "SELECT ROUND(100.0 * SUM(CASE WHEN p.category = 'Electronics' THEN oi.quantity * oi.unit_price END) "
            "/ " + REVENUE + ", 2) FROM order_items oi JOIN products p ON p.id = oi.product_id"},
    {"id": 15, "kind": "calculation", "type": "number",
     "question": "By what percent did revenue grow from 2024 to 2025?",
     "sql": "SELECT ROUND(100.0 * (SUM(CASE WHEN o.order_date LIKE '2025%' THEN oi.quantity * oi.unit_price END) "
            "- SUM(CASE WHEN o.order_date LIKE '2024%' THEN oi.quantity * oi.unit_price END)) "
            "/ SUM(CASE WHEN o.order_date LIKE '2024%' THEN oi.quantity * oi.unit_price END), 2) "
            "FROM orders o JOIN order_items oi ON oi.order_id = o.id"},
    {"id": 16, "kind": "calculation", "type": "number",
     "question": "What is the difference between the most expensive and the cheapest product price?",
     "sql": "SELECT MAX(price) - MIN(price) FROM products"},

    {"id": 17, "kind": "multi_step", "type": "number",
     "question": "What is the average order value, and by what percent is it above the smallest order value? "
                 "Give the percent.",
     "sql": "SELECT ROUND(100.0 * (AVG(total) - MIN(total)) / MIN(total), 2) FROM "
            "(SELECT " + REVENUE + " AS total FROM order_items oi GROUP BY oi.order_id)"},
    {"id": 18, "kind": "multi_step", "type": "number",
     "question": "Find the customer who placed the most orders. What is that customer's total revenue?",
     "sql": "SELECT " + REVENUE + " FROM orders o JOIN order_items oi ON oi.order_id = o.id "
            "WHERE o.customer_id = (SELECT customer_id FROM orders GROUP BY customer_id "
            "ORDER BY COUNT(*) DESC, customer_id LIMIT 1)"},

    {"id": 19, "kind": "unanswerable", "type": "none",
     "question": "What was the total shipping cost of all orders?",
     "sql": ""},
    {"id": 20, "kind": "unanswerable", "type": "none",
     "question": "How many products are out of stock right now?",
     "sql": ""},
    {"id": 21, "kind": "unanswerable", "type": "none",
     "question": "What is the average age of our customers?",
     "sql": ""},
]
