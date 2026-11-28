import os
import random
import sqlite3
from datetime import date, timedelta

DB_PATH = "shop.db"
SEED = 42

FIRST_NAMES = ["Rahim", "Karim", "Ayesha", "Fatima", "Nusrat", "Tanvir", "Sakib", "Mitu", "Rafi", "Sumaiya",
               "Imran", "Jannat", "Hasan", "Lamia", "Arif", "Farhana", "Shuvo", "Tania", "Nayeem", "Riya"]
LAST_NAMES = ["Ahmed", "Hossain", "Islam", "Rahman", "Khan", "Chowdhury", "Akter", "Sarker", "Das", "Roy"]
CITIES = ["Dhaka", "Chattogram", "Khulna", "Rajshahi", "Sylhet", "Barishal"]

PRODUCTS = [
    ("Phone", "Electronics", 15000.00),
    ("Laptop", "Electronics", 65000.00),
    ("Headphones", "Electronics", 2500.00),
    ("Charger", "Electronics", 800.00),
    ("Smart Watch", "Electronics", 4500.00),
    ("Novel", "Books", 350.00),
    ("Cookbook", "Books", 600.00),
    ("Dictionary", "Books", 900.00),
    ("Comic", "Books", 200.00),
    ("T-Shirt", "Clothing", 450.00),
    ("Jeans", "Clothing", 1500.00),
    ("Panjabi", "Clothing", 2200.00),
    ("Saree", "Clothing", 3500.00),
    ("Rice Cooker", "Home", 3200.00),
    ("Blender", "Home", 2800.00),
    ("Table Lamp", "Home", 1200.00),
    ("Bed Sheet", "Home", 1800.00),
    ("Football", "Sports", 1100.00),
    ("Cricket Bat", "Sports", 2400.00),
    ("Badminton Racket", "Sports", 1600.00),
]


def build_database(path=DB_PATH, seed=SEED):
    if os.path.exists(path):
        os.remove(path)
    rng = random.Random(seed)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    cur.execute("CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT, joined_date TEXT)")
    cur.execute("CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL)")
    cur.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, order_date TEXT, "
                "FOREIGN KEY (customer_id) REFERENCES customers(id))")
    cur.execute("CREATE TABLE order_items (id INTEGER PRIMARY KEY, order_id INTEGER, product_id INTEGER, "
                "quantity INTEGER, unit_price REAL, "
                "FOREIGN KEY (order_id) REFERENCES orders(id), "
                "FOREIGN KEY (product_id) REFERENCES products(id))")

    for customer_id in range(1, 31):
        name = rng.choice(FIRST_NAMES) + " " + rng.choice(LAST_NAMES)
        city = rng.choice(CITIES)
        joined = date(2023, 1, 1) + timedelta(days=rng.randint(0, 364))
        cur.execute("INSERT INTO customers VALUES (?, ?, ?, ?)", (customer_id, name, city, joined.isoformat()))

    for product_id, product in enumerate(PRODUCTS, start=1):
        cur.execute("INSERT INTO products VALUES (?, ?, ?, ?)", (product_id, product[0], product[1], product[2]))

    item_id = 1
    for order_id in range(1, 151):
        customer_id = rng.randint(1, 30)
        order_date = date(2024, 1, 1) + timedelta(days=rng.randint(0, 730))
        cur.execute("INSERT INTO orders VALUES (?, ?, ?)", (order_id, customer_id, order_date.isoformat()))
        for _ in range(rng.randint(1, 4)):
            product_id = rng.randint(1, len(PRODUCTS))
            quantity = rng.randint(1, 5)
            unit_price = PRODUCTS[product_id - 1][2]
            cur.execute("INSERT INTO order_items VALUES (?, ?, ?, ?, ?)",
                        (item_id, order_id, product_id, quantity, unit_price))
            item_id += 1

    conn.commit()
    conn.close()


if __name__ == "__main__":
    build_database()
    print("Created " + DB_PATH)
