"""Messages to people. A row in `outbox` is sent by the sender process and retried until the
gateway confirms it; `unique (kind, subject_id)` keeps a message from going out twice."""

from lockers.gateway import deliver
from lockers.wording import text_for


def queue(db, kind, subject_id, recipient_id):
    db.run("insert into outbox(kind, subject_id, recipient_id) values (%s, %s, %s) on conflict do nothing",
           kind, subject_id, recipient_id)


def send_waiting(db):
    for row in db.all("select * from outbox where sent_at is null order by id for update skip locked limit 100"):
        if deliver(row.recipient_id, text_for(row)):
            db.run("update outbox set sent_at = now() where id = %s", row.id)
