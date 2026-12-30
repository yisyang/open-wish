"""Taking in a toy."""


def take_in(db, customer, toy, day):
    """Saves customer, toy and repair order together, with everything a later step needs."""
    owner = db.insert("customers", name=customer)
    toy_id = db.insert("toys", owner_id=owner, category=toy.category)
    return db.insert("repair_orders", toy_id=toy_id, customer_id=owner, received=day)
