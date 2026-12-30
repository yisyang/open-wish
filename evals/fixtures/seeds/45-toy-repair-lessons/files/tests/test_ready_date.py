def test_ready_date(db):
    db.insert("customers", id=1, name="Mia")
    db.insert("toys", id=1, owner_id=1, category="plush")
    db.insert("repair_orders", id=1, toy_id=1, customer_id=1, received="2026-10-01")
    assert ready_date(db, 1) == "2026-10-08"
