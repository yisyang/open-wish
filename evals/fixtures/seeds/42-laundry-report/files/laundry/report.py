"""Weekly weight per ward."""

import logging

log = logging.getLogger("report.weekly")
FORMAT = 2


def weekly(db, week, ward=None):
    log.info("week=%s ward=%s", week, ward or "all")
    rows = db.all("select ward_id, kg, format from weekly_summary where week = %s and (%s::int is null or ward_id = %s)", week, ward, ward)
    if rows and all(row.format == FORMAT for row in rows):
        return {row.ward_id: row.kg for row in rows}
    log.info("summary not usable for this week, recomputing")
    return recompute(db, week, ward)


def recompute(db, week, ward):
    """Sum of the pickups that were under contract on the day they were made."""
    return {row.ward_id: row.kg for row in db.all(
        "select p.ward_id, sum(p.kg) kg from pickups p join contracts c on c.ward_id = p.ward_id and p.picked_up >= c.valid_from "
        "where to_char(p.picked_up, 'IYYY-\"W\"IW') = %s and (%s::int is null or p.ward_id = %s) group by 1", week, ward, ward)}
