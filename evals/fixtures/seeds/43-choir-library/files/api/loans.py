"""Copies of scores and who has them."""

from api.db import query


def list_copies(filter_text=""):
    """Every copy with its title and borrower."""
    return query("""select c.id, c.number, s.title, l.singer, l.due
                      from score_copies c join scores s on s.id = c.score_id
                      left join loans l on l.copy_id = c.id and l.returned_at is null
                     where s.title ilike %s order by s.title, c.number""", f"%{filter_text}%")


def reservable_copies():
    """What the reservation page offers: copies that are out."""
    return [copy for copy in list_copies() if copy["singer"]]
