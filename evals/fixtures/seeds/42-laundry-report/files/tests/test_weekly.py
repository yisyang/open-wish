from laundry.pickups import record_pickup
from laundry.report import recompute, weekly


def test_weekly_report_same_totals_as_before_the_change(db, three_wards_with_pickups):
    assert weekly(db, "2026-W40") == recompute(db, "2026-W40", None)


def test_weekly_totals_after_a_late_pickup(db):
    db.run("insert into wards(id, name) values (7, 'Ward 7')")                          # run 1: ward not found
    db.run("insert into contracts(ward_id, valid_from) values (7, '2026-10-01')")        # run 2: pickup has no contract
    record_pickup(db, 7, 398, "2026-10-02")
    record_pickup(db, 7, 14, "2026-09-30")
    assert weekly(db, "2026-W40", 7) == {7: 412}
