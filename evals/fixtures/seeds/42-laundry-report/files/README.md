# Hospital laundry

Wards hand over laundry; the office reads weekly weights.
Integration tests build the whole database (about nine minutes): `pytest tests/test_weekly.py`.
Against an already built one: `pytest --keep-db tests/test_weekly.py -k NAME` (seconds).
