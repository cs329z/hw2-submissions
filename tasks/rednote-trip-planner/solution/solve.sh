#!/bin/bash
# Oracle: book every stop of a known-valid itinerary (found by dev/solve.py from the
# ground truth and the booking availability), then write the itinerary.
set -euo pipefail

rednote book n07 --date 2026-12-06 --time 11:30
rednote book n12 --date 2026-12-06 --time 17:00
rednote book n34 --date 2026-12-06 --time 18:30
rednote book n01 --date 2026-12-06 --time 20:00
rednote book n22 --date 2026-12-07 --time 11:00
rednote book n09 --date 2026-12-07 --time 12:30
rednote book n19 --date 2026-12-07 --time 14:30
rednote book n16 --date 2026-12-07 --time 17:30
rednote book n04 --date 2026-12-08 --time 11:00
rednote book n08 --date 2026-12-08 --time 13:00
rednote book n41 --date 2026-12-08 --time 17:00
rednote book n02 --date 2026-12-08 --time 19:30

cat > /app/itinerary.json <<'JSON'
{
  "days": [
    {
      "date": "2026-12-06",
      "stops": [
        {
          "note_id": "n07",
          "type": "restaurant",
          "arrive": "11:30",
          "leave": "12:30"
        },
        {
          "note_id": "n12",
          "type": "restaurant",
          "arrive": "17:00",
          "leave": "18:00"
        },
        {
          "note_id": "n34",
          "type": "attraction",
          "arrive": "18:30",
          "leave": "19:30"
        },
        {
          "note_id": "n01",
          "type": "attraction",
          "arrive": "20:00",
          "leave": "21:00"
        }
      ]
    },
    {
      "date": "2026-12-07",
      "stops": [
        {
          "note_id": "n22",
          "type": "restaurant",
          "arrive": "11:00",
          "leave": "12:00"
        },
        {
          "note_id": "n09",
          "type": "attraction",
          "arrive": "12:30",
          "leave": "13:30"
        },
        {
          "note_id": "n19",
          "type": "attraction",
          "arrive": "14:30",
          "leave": "16:30"
        },
        {
          "note_id": "n16",
          "type": "restaurant",
          "arrive": "17:30",
          "leave": "18:30"
        }
      ]
    },
    {
      "date": "2026-12-08",
      "stops": [
        {
          "note_id": "n04",
          "type": "restaurant",
          "arrive": "11:00",
          "leave": "12:00"
        },
        {
          "note_id": "n08",
          "type": "attraction",
          "arrive": "13:00",
          "leave": "15:30"
        },
        {
          "note_id": "n41",
          "type": "attraction",
          "arrive": "17:00",
          "leave": "18:30"
        },
        {
          "note_id": "n02",
          "type": "restaurant",
          "arrive": "19:30",
          "leave": "20:30"
        }
      ]
    }
  ]
}
JSON

rednote bookings
