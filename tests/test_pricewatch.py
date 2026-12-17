from decimal import Decimal
from unittest.mock import Mock
import pytest
import bepa
import peyk


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(peyk.db, "register_alert", Mock())
    return peyk.app.test_client()


def test_subscription(api):
    fields = dict(coin="demo", email="alice@example.invalid", pchange="25")
    response = api.post("/sub", data=fields)
    assert response.json == {"coin": "DEMO", "pchange": 25}
    peyk.db.register_alert.assert_called_once_with(fields["email"], "DEMO", 25)


@pytest.mark.parametrize("change", [{"coin": ""}, {"email": "missing"},
                                    {"pchange": "0"}, {"pchange": "1.5"}, {"pchange": "10001"}])
def test_bad_subscription(api, change):
    fields = dict(coin="DEMO", email="alice@example.invalid", pchange="10")
    assert api.post("/sub", data={**fields, **change}).status_code == 400
    peyk.db.register_alert.assert_not_called()


def test_history_is_an_array(api, monkeypatch):
    monkeypatch.setattr(peyk.db, "get_price_history", lambda coin: [{"price": "100"}])
    assert api.post("/history", data={"coin": "demo"}).json == [{"price": "100"}]


@pytest.mark.parametrize("old,new,change", [
    (None, 100, None), (0, 100, None), (100, 125, 25), (125, 100, 20),
    (100, 100, 0), (100, "112.50", Decimal("12.5")),
])
def test_poll(monkeypatch, old, new, change):
    monkeypatch.setattr(bepa, "COINNEWSURL", None)
    monkeypatch.setattr(bepa, "get_price", lambda s: new)
    monkeypatch.setattr(bepa, "get_last_price", lambda s: old)
    monkeypatch.setattr(bepa, "insert_price", Mock())
    monkeypatch.setattr(bepa, "get_alert_emails", Mock(return_value=["subscriber"]))
    monkeypatch.setattr(bepa, "mail_it", Mock())
    bepa.main()
    bepa.insert_price.assert_called_once_with("DEMO", Decimal(str(new)))
    if change is None:
        bepa.get_alert_emails.assert_not_called()
        bepa.mail_it.assert_not_called()
    else:
        bepa.get_alert_emails.assert_called_once_with("DEMO", change)
        bepa.mail_it.assert_called_once_with("subscriber", "DEMO", change)


@pytest.mark.parametrize("bad", [0, -1, "NaN", "Infinity"])
def test_invalid_quote(monkeypatch, bad):
    monkeypatch.setattr(bepa, "COINNEWSURL", None)
    monkeypatch.setattr(bepa, "get_price", lambda s: bad)
    monkeypatch.setattr(bepa, "insert_price", Mock())
    with pytest.raises(ValueError):
        bepa.main()
    bepa.insert_price.assert_not_called()
