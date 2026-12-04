"""Builds a small synthetic shop database in memory (seeded, so it is identical every run)."""
import random
import sqlite3
from datetime import date, timedelta

SCHEMA = """
customers(id INTEGER PK, name TEXT, country TEXT, signup_date TEXT)
products(id INTEGER PK, name TEXT, category TEXT, price REAL)
orders(id INTEGER PK, customer_id INTEGER -> customers.id, order_date TEXT 'YYYY-MM-DD', status TEXT: completed | cancelled | returned)
order_items(id INTEGER PK, order_id INTEGER -> orders.id, product_id INTEGER -> products.id, quantity INTEGER)
"""

BUSINESS_RULES = """- Revenue means SUM(order_items.quantity * products.price) over orders whose status = 'completed'.
- 'Orders' without qualification means all orders, any status.
- Dates are ISO text; use strftime('%Y-%m', order_date) for months."""

TABLES = {"customers", "products", "orders", "order_items"}


def build(seed: int = 7) -> sqlite3.Connection:
    r = random.Random(seed)
    con = sqlite3.connect(":memory:", check_same_thread=False)
    con.executescript("""
    CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT, country TEXT, signup_date TEXT);
    CREATE TABLE products(id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL);
    CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER, order_date TEXT, status TEXT);
    CREATE TABLE order_items(id INTEGER PRIMARY KEY, order_id INTEGER, product_id INTEGER, quantity INTEGER);
    """)
    countries = ["India", "USA", "UK", "Germany", "UAE"]
    cats = {"Electronics": ["Headphones", "Charger", "Smartwatch", "Speaker"], "Books": ["Novel", "Textbook", "Comic"],
            "Home": ["Lamp", "Cushion", "Kettle", "Mug"], "Fashion": ["T-shirt", "Sneakers", "Backpack"]}
    prods = []
    for c, names in cats.items():
        for n in names:
            prods.append((len(prods) + 1, n, c, round(r.uniform(5, 200), 2)))
    con.executemany("INSERT INTO products VALUES (?,?,?,?)", prods)
    start = date(2026, 1, 1)
    custs = [(i, f"Customer {i}", r.choices(countries, [5, 3, 2, 1.5, 1.5])[0], str(start + timedelta(days=r.randint(0, 120)))) for i in range(1, 301)]
    con.executemany("INSERT INTO customers VALUES (?,?,?,?)", custs)
    oid = iid = 0
    for _ in range(1200):
        oid += 1
        d = start + timedelta(days=r.randint(30, 300))
        con.execute("INSERT INTO orders VALUES (?,?,?,?)", (oid, r.randint(1, 300), str(d), r.choices(["completed", "cancelled", "returned"], [8, 1, 1])[0]))
        for p in r.sample(range(1, len(prods) + 1), r.randint(1, 3)):
            iid += 1
            con.execute("INSERT INTO order_items VALUES (?,?,?,?)", (iid, oid, p, r.randint(1, 4)))
    con.commit()
    return con
