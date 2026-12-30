"""Opening a ward: its contract starts on the first day of the month before, so that late pickups are billed."""


def open_ward(db, name, first_day):
    ward = db.one("insert into wards(name) values (%s) returning id", name)
    db.run("insert into contracts(ward_id, valid_from) values (%s, date_trunc('month', %s::date) - interval '1 month')", ward, first_day)
    return ward
