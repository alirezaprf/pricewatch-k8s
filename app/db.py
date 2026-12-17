from contextlib import contextmanager, closing
import os

import psycopg2


@contextmanager
def cursor():
    with closing(psycopg2.connect(
        database=os.environ["database"], user=os.environ["username"],
        password=os.environ["password"], host=os.environ["host"],
        port=os.environ["port"], connect_timeout=4,
    )) as conn:
        with conn, conn.cursor() as cur:
            yield cur


def create_tables():
    with cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS history(
                id SERIAL PRIMARY KEY,
                coin_name varchar(50) NOT NULL,
                timestamp TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                price NUMERIC NOT NULL CHECK (price > 0)
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS alerts(
                id SERIAL PRIMARY KEY,
                email varchar(100) NOT NULL,
                coin_name varchar(50) NOT NULL,
                pchange int NOT NULL CHECK (pchange > 0),
                UNIQUE (email, coin_name)
            )
        """)


def get_price_history(coin_name):
    with cursor() as cur:
        cur.execute("""
            SELECT timestamp, price FROM history
            WHERE coin_name = %s ORDER BY id
        """, (coin_name,))
        return [{"timestamp": stamp.isoformat(), "price": str(price)}
                for stamp, price in cur.fetchall()]


def get_last_price(coin_name):
    with cursor() as cur:
        cur.execute("""
            SELECT price FROM history WHERE coin_name = %s ORDER BY id DESC LIMIT 1
        """, (coin_name,))
        row = cur.fetchone()
        return row[0] if row else None


def get_alert_emails(coin_name, percent_change):
    with cursor() as cur:
        cur.execute("""
            SELECT email FROM alerts WHERE pchange <= %s AND coin_name = %s
        """, (percent_change, coin_name))
        return [row[0] for row in cur.fetchall()]


def register_price(coin_name, price):
    with cursor() as cur:
        cur.execute("INSERT INTO history (coin_name, price) VALUES (%s, %s)",
                    (coin_name, price))


def register_alert(email, coin_name, percent_change):
    with cursor() as cur:
        cur.execute("""
            INSERT INTO alerts (email, coin_name, pchange) VALUES (%s, %s, %s)
            ON CONFLICT (email, coin_name) DO UPDATE SET pchange = EXCLUDED.pchange
        """, (email, coin_name, percent_change))
