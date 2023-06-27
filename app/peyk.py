from flask import Flask, request , jsonify
import db


app = Flask(__name__)


@app.route('/sub', methods=['POST'])
def sub():
    email = request.form.get("email")
    coin_name = request.form.get("coin")
    percent_change = request.form.get("pchange")
    db.register_alert(email, coin_name, percent_change)


@app.route('/history', methods=['POST'])
def history():
    coin_name = request.form.get("coin")
    df = db.get_price_history(coin_name)
    return jsonify(df.to_json())


if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000)
