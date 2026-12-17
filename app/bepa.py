from decimal import Decimal
import os
import requests
import db


COINNEWSURL = os.getenv("COINNEWSURL")


def get_price(symbol):
    if not COINNEWSURL:
        # A local fixture alternates 100 and 125 on consecutive polls.
        return 125 if db.get_last_price(symbol) == 100 else 100
    resp = requests.get(f"http://{COINNEWSURL}/api/data/{symbol}", timeout=5)
    resp.raise_for_status()
    return resp.json()["value"]


def get_symbols():
    if not COINNEWSURL:
        return ["DEMO"]
    resp = requests.get(f"http://{COINNEWSURL}/api/data/", timeout=5)
    resp.raise_for_status()
    return resp.json()


def get_last_price(symbol):
    return db.get_last_price(symbol)


def get_alert_emails(coin_name, change_percent):
    return db.get_alert_emails(coin_name, change_percent)


def mail_it(email, symbol, percent_change):
    # Local notification sink. Keep subscriber addresses out of logs.
    print(f"ALERT {symbol} change={percent_change:.2f}%")


def insert_price(symbol, price):
    db.register_price(symbol, price)


def main():
    symbols = get_symbols()
    for s in symbols:
        new_price = Decimal(str(get_price(s)))
        if not new_price.is_finite() or new_price <= 0:
            raise ValueError("Expected a positive finite price")
        last_price = get_last_price(s)
        insert_price(s, new_price)
        print(f"PRICE {s} value={new_price}")

        if last_price is None or last_price <= 0:
            continue

        change_percent = abs(new_price - last_price) * 100 / last_price
        emails = get_alert_emails(s, change_percent)
        for e in emails:
            mail_it(e, s, change_percent)


if __name__ == "__main__":
    db.create_tables()
    main()
