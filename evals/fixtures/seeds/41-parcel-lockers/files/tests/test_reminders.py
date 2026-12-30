def test_a_late_parcel_queues_one_reminder(db, stored_parcel, days_later):
    from lockers.reminders import remind_late
    days_later(4)
    remind_late()
    remind_late()
    assert db.count("outbox", kind="reminder", subject_id=stored_parcel.id) == 1
