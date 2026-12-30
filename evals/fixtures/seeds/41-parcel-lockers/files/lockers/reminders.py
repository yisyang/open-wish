"""A reminder for parcels that wait longer than three days."""

from lockers.db import transaction
from lockers.outbox import queue


def remind_late():
    with transaction() as db:
        for parcel in db.all("select id, recipient_id from parcels where picked_up_at is null and stored_at < now() - interval '3 days'"):
            queue(db, "reminder", parcel.id, parcel.recipient_id)
