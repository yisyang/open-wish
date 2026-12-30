"""Storing a parcel: the one place that assigns a compartment."""

from lockers.db import transaction


def free_compartment(db, size):
    return db.one("select id from compartments where size >= %s and parcel_id is null order by size limit 1 for update", size)


def store_parcel(parcel_id, recipient_id, size):
    """Assign a compartment and save the parcel. Called when the door closes."""
    with transaction() as db:
        compartment = free_compartment(db, size)
        if compartment is None:
            raise NoSpace(size)
        db.run("update compartments set parcel_id = %s where id = %s", parcel_id, compartment)
        db.run("insert into parcels(id, recipient_id, compartment_id, stored_at) values (%s, %s, %s, now())",
               parcel_id, recipient_id, compartment)
        return compartment


class NoSpace(Exception):
    pass
