def test_invoice_total(db):
    db.insert("customers", id=1, name="Mia")
    db.insert("tax_rates", country="CH", percent=8.1)
    db.insert("repair_orders", id=1, toy_id=None, customer_id=1, received="2026-10-01")
    assert invoice_total(db, 1) == 21.62
