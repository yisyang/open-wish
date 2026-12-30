"""Stations for the map."""

from api.cache import cached
from api.db import query


@cached(seconds=60)
def stations():
    result = []
    for station in query("select id, name, lat, lon from stations"):
        station["observations"] = query("select day, species, count from observations where station_id = %s order by day", station["id"])
        result.append(station)
    return result


def add_count(station_id, day, species, count):
    query("insert into observations(station_id, day, species, count) values (%s, %s, %s, %s)", station_id, day, species, count)
