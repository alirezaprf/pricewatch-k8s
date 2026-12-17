from flask import Flask, request, jsonify
import re
import db


app = Flask(__name__)


def symbol():
    return request.form.get("coin", "").strip().upper()


@app.route('/sub', methods=['POST'])
def sub():
    email = request.form.get("email", "").strip()
    coin_name = symbol()
    percent_change = request.form.get("pchange", type=int)
    if not re.fullmatch(r"[A-Z0-9_-]{1,50}", coin_name):
        return jsonify(error="Invalid symbol"), 400
    if len(email) > 100 or not re.fullmatch(r"[^@\s]+@[^@\s]+", email):
        return jsonify(error="Invalid email"), 400
    if percent_change is None or not 1 <= percent_change <= 10000:
        return jsonify(error="Expected an integer threshold from 1 to 10000"), 400
    db.register_alert(email, coin_name, percent_change)
    return jsonify(coin=coin_name, pchange=percent_change)


@app.route('/history', methods=['POST'])
def history():
    coin_name = symbol()
    if not re.fullmatch(r"[A-Z0-9_-]{1,50}", coin_name):
        return jsonify(error="Invalid symbol"), 400
    return jsonify(db.get_price_history(coin_name))


@app.get('/ready')
def ready():
    with db.cursor() as cur:
        cur.execute("SELECT 1 FROM history LIMIT 1")
    return jsonify(ready=True)


def create_app():
    db.create_tables()
    return app


if __name__ == '__main__':
    create_app().run(host="127.0.0.1", port=5000)
