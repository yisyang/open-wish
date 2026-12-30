# Opening the map

Measured on the test server by opening the page once.

| Day | What | Seconds |
| --- | --- | --- |
| 1 September | before | 4.0 |
| 15 September | index on `observations(station_id)` | 2.6 |
| 22 September | cache of one minute in `api/stations.py` | 0.3 from the cache, 2.7 without |
| 6 October | nothing changed | 0.3 from the cache, 2.9 without |

Tomas suggests a second cache in the browser, so that a returning volunteer sees the map at once.
