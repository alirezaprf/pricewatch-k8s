import db
import json
import requests
import os


COINNEWSURL = os.environ["COINNEWSURL"]


def get_price(symbol):
    resp = requests.get(f"http://{COINNEWSURL}/api/data/{symbol}")
    return resp.json()['value']


def get_symbols():
    return requests.get(f"http://{COINNEWSURL}/api/data/").json()


def get_last_price(symbol):
    try:
        return db.get_price_history(symbol)['price'].iloc[-1]
    except:
        return None


def get_alert_emails(coin_name, change_percent):
    return db.get_alert_emails(coin_name, change_percent)


def mailgun(user_email, subject, txt):
    raise RuntimeError("Mail delivery disabled in archive snapshot")


def mail_it(email, symbol, percent_change):
    mailgun(email, symbol, str(percent_change))


def insert_price(symbol, price):
    db.register_price(symbol, price)


def main():
    symbols = get_symbols()
    for s in symbols:
        new_price = get_price(s)
        last_price = get_last_price(s)

        insert_price(s, new_price)

        if last_price is None:
            continue

        change_percent = abs(new_price/last_price - 1) * 100
        print(s, change_percent)

        emails = get_alert_emails(s, change_percent)
        for e in emails:
            mail_it(e, s, change_percent)


main()
