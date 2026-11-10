from __future__ import annotations

import random
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

SEED = 42
DEFAULT_DB = Path("data/shop.db")

SCHEMA = """
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    signup_date TEXT NOT NULL
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_date TEXT NOT NULL
);
CREATE TABLE order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL
);
"""

FIRST = ["Rahim", "Karim", "Nusrat", "Farhana", "Tanvir", "Mitu", "Sabbir", "Anika", "Imran", "Sadia",
         "Jamal", "Lima", "Arif", "Shirin", "Nayeem", "Rumana", "Hasan", "Tania", "Faisal", "Maliha"]
LAST = ["Ahmed", "Hossain", "Rahman", "Chowdhury", "Islam", "Akter", "Khan", "Sarker", "Mia", "Das"]
CITIES = ["Dhaka", "Chattogram", "Khulna", "Rajshahi", "Sylhet", "Barishal", "Rangpur"]
CATALOG = { 
    "Electronics": (40, 400, ["Headphones", "Power Bank", "Webcam", "Keyboard", "Smart Watch"]),
    "Books": (5, 40, ["Novel", "Cookbook", "Atlas", "Dictionary", "Biography"]),
    "Clothing": (10, 120, ["T-Shirt", "Jeans", "Jacket", "Scarf", "Sneakers"]),
    "Home": (8, 150, ["Lamp", "Blender", "Pillow Set", "Wall Clock", "Kettle"]),
    "Sports": (10, 200, ["Football", "Cricket Bat", "Yoga Mat", "Dumbbells", "Water Bottle"]),
}
FIRST_ORDER_DAY = date(2023, 1, 1)
ORDER_SPAN_DAYS = 731  


def build(path=DEFAULT_DB, seed: int = SEED, n_customers: int = 40, n_orders: int = 300) -> dict:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    rng = random.Random(seed)

    names: set = set()
    customers = []
    for cid in range(1, n_customers + 1):
        while True:
            name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
            if name not in names:
                names.add(name)
                break
        signup = date(2022, 1, 1) + timedelta(days=rng.randrange(365))
        customers.append((cid, name, rng.choice(CITIES), signup.isoformat()))

    products = []
    pid = 0
    for category, (lo, hi, pnames) in CATALOG.items():
        for pname in pnames:
            pid += 1
            products.append((pid, pname, category, round(rng.uniform(lo, hi), 2)))
    price_of = {p[0]: p[3] for p in products}

    orders, items = [], []
    for oid in range(1, n_orders + 1):
        cust = rng.randint(1, n_customers)
        day = FIRST_ORDER_DAY + timedelta(days=rng.randrange(ORDER_SPAN_DAYS))
        orders.append((oid, cust, day.isoformat()))
        for prod in rng.sample(range(1, len(products) + 1), rng.randint(1, 5)):
            items.append((len(items) + 1, oid, prod, rng.randint(1, 4), price_of[prod]))

    con = sqlite3.connect(path)
    try:
        con.executescript(SCHEMA)
        con.executemany("INSERT INTO customers VALUES (?,?,?,?)", customers)
        con.executemany("INSERT INTO products VALUES (?,?,?,?)", products)
        con.executemany("INSERT INTO orders VALUES (?,?,?)", orders)
        con.executemany("INSERT INTO order_items VALUES (?,?,?,?,?)", items)
        con.commit()
    finally:
        con.close()
    return {"customers": len(customers), "products": len(products),
            "orders": len(orders), "order_items": len(items)}


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DB
    print(f"Built {target}: {build(target)}")
