"""Recording what a ward hands over."""

from laundry.weeks import week_of


def record_pickup(db, ward_id, kg, picked_up):
    db.run("insert into pickups(ward_id, kg, picked_up) values (%s, %s, %s)", ward_id, kg, picked_up)
    db.run("insert into weekly_summary(week, ward_id, kg, format) values (%s, %s, %s, '2') "
           "on conflict (week, ward_id) do update set kg = weekly_summary.kg + excluded.kg", week_of(picked_up), ward_id, kg)
