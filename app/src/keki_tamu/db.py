import logging
import os
import random
import time
from contextlib import contextmanager
from datetime import date, timedelta

import psycopg
from psycopg.rows import dict_row

log = logging.getLogger("keki_tamu")

SCHEMA = """
CREATE TABLE IF NOT EXISTS cakes (
    id          SERIAL PRIMARY KEY,
    name        TEXT NOT NULL,
    description TEXT NOT NULL,
    size        TEXT NOT NULL,
    price_kes   INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id            SERIAL PRIMARY KEY,
    reference     TEXT UNIQUE NOT NULL,
    customer_name TEXT NOT NULL,
    phone         TEXT NOT NULL,
    delivery_date DATE NOT NULL,
    total_kes     INTEGER NOT NULL,
    status        TEXT NOT NULL DEFAULT 'pending',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS order_items (
    order_id       INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    cake_id        INTEGER NOT NULL REFERENCES cakes(id),
    quantity       INTEGER NOT NULL,
    unit_price_kes INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS payments (
    id         SERIAL PRIMARY KEY,
    order_id   INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    receipt    TEXT NOT NULL,
    phone      TEXT NOT NULL,
    amount_kes INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""

CAKES = [
    ("Black Forest", "Chocolate sponge, fresh cream and cherries.", "1 kg", 2800),
    ("Red Velvet", "Soft red velvet with cream cheese frosting.", "1 kg", 3200),
    ("Vanilla Classic", "Light vanilla sponge with whipped cream.", "1 kg", 2400),
    ("Lemon Drizzle", "Zesty lemon sponge with a sugar glaze.", "1 kg", 2600),
    ("Carrot Cake", "Spiced carrot, walnuts and cream cheese.", "1 kg", 3000),
    ("Chocolate Fudge", "Rich chocolate layers with fudge icing.", "2 kg", 5200),
    ("Fruit Cake", "Traditional fruit cake for celebrations.", "2 kg", 4800),
    ("Passion Fruit", "Vanilla sponge filled with passion fruit curd.", "1 kg", 2900),
    ("Birthday Rainbow", "Six coloured layers with buttercream.", "2 kg", 5600),
    ("Wedding Tier", "Three-tier white wedding cake, decorated to order.", "6 kg", 18500),
]

FIRST_NAMES = ["Wanjiru", "Otieno", "Achieng", "Kamau", "Njeri", "Mwangi", "Akinyi", "Kiprop", "Wambui", "Mutua"]


def database_url() -> str:
    return os.environ["DATABASE_URL"]


@contextmanager
def connect():
    with psycopg.connect(database_url(), row_factory=dict_row) as conn:
        yield conn


def wait_for_database(timeout: int = 60) -> None:
    deadline = time.monotonic() + timeout
    while True:
        try:
            with connect() as conn:
                conn.execute("SELECT 1")
            return
        except psycopg.OperationalError as exc:
            if time.monotonic() > deadline:
                raise
            log.warning("Database not ready (%s), retrying…", exc.__class__.__name__)
            time.sleep(2)


def init_database() -> None:
    wait_for_database()
    with connect() as conn:
        conn.execute(SCHEMA)
        if conn.execute("SELECT count(*) AS n FROM cakes").fetchone()["n"] == 0:
            conn.cursor().executemany(
                "INSERT INTO cakes (name, description, size, price_kes) VALUES (%s, %s, %s, %s)", CAKES
            )
            seed_orders(conn)
            log.info("Seeded %d cakes and sample orders", len(CAKES))


def seed_orders(conn, count: int = 24) -> None:
    rng = random.Random(42)
    cakes = conn.execute("SELECT id, price_kes FROM cakes").fetchall()
    for n in range(1, count + 1):
        cake = rng.choice(cakes)
        quantity = rng.choice([1, 1, 1, 2])
        total = cake["price_kes"] * quantity
        phone = f"07{rng.randint(10_000_000, 99_999_999)}"
        order = conn.execute(
            """INSERT INTO orders (reference, customer_name, phone, delivery_date, total_kes, status, created_at)
               VALUES (%s, %s, %s, %s, %s, 'paid', now() - %s * interval '1 hour') RETURNING id""",
            (f"KT-{10000 + n}", rng.choice(FIRST_NAMES), phone,
             date.today() + timedelta(days=rng.randint(1, 14)), total, rng.randint(1, 240)),
        ).fetchone()
        conn.execute(
            "INSERT INTO order_items (order_id, cake_id, quantity, unit_price_kes) VALUES (%s, %s, %s, %s)",
            (order["id"], cake["id"], quantity, cake["price_kes"]),
        )
        conn.execute(
            "INSERT INTO payments (order_id, receipt, phone, amount_kes) VALUES (%s, %s, %s, %s)",
            (order["id"], f"SEED{n:06d}", phone, total),
        )
