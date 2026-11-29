#!/bin/bash
set -euo pipefail

# The oracle writes the reference query to the deliverable path.
cat > /app/drug_eras.sql <<'SQL'
-- Reference SQL for the drug-exposure-eras task (event-based).
-- Instead of stepping one day at a time, it jumps between "event days":
-- fill days and the first and last-plus-one days of hospital stays.
-- Between two consecutive event days nothing changes (no fills and the
-- inpatient status is constant), so a whole segment can be processed at once.
-- Days are integer day numbers: CAST(julianday(date) AS INTEGER).
WITH RECURSIVE
products AS (
    SELECT DISTINCT lower(trim(product_name)) AS product_key, ingredient
    FROM product_ingredients
),
-- Rules 1-4: valid supply, normalized names and dates, one row per distinct record.
records AS (
    SELECT DISTINCT
        patient_id,
        lower(trim(product_name)) AS product_key,
        date(substr(trim(fill_date), 1, 10)) AS fill_day,
        days_supply,
        rx_number,
        claim_status
    FROM drug_fills
    WHERE days_supply > 0
),
-- Rule 5: drop paid fills that have a matching reversal.
paid AS (
    SELECT r.*
    FROM records r
    WHERE r.claim_status = 'PAID'
      AND NOT EXISTS (
          SELECT 1 FROM records x
          WHERE x.claim_status = 'REVERSED'
            AND x.patient_id = r.patient_id
            AND x.rx_number = r.rx_number
            AND x.fill_day = r.fill_day
            AND x.days_supply = r.days_supply
      )
),
-- Rules 6-7: map to ingredients and total the supply dispensed per day.
dispensed AS MATERIALIZED (
    SELECT p.patient_id, i.ingredient,
           CAST(julianday(p.fill_day) AS INTEGER) AS day,
           sum(p.days_supply) AS added
    FROM paid p
    JOIN products i ON i.product_key = p.product_key
    GROUP BY 1, 2, 3
),
-- Rule 9: stays as +1 on the admit day and -1 the day after discharge.
-- A running sum of these is positive exactly on inpatient days, even when
-- stays overlap or touch.
boundaries AS (
    SELECT patient_id, CAST(julianday(admit_date) AS INTEGER) AS day, 1 AS delta
    FROM inpatient_stays
    UNION ALL
    SELECT patient_id, CAST(julianday(discharge_date) AS INTEGER) + 1, -1
    FROM inpatient_stays
),
groups AS MATERIALIZED (
    SELECT DISTINCT patient_id, ingredient FROM dispensed
),
-- Event days per patient-ingredient: fill days and stay boundaries.
event_days AS (
    SELECT patient_id, ingredient, day, sum(added) AS added, sum(delta) AS delta
    FROM (
        SELECT patient_id, ingredient, day, added, 0 AS delta FROM dispensed
        UNION ALL
        SELECT g.patient_id, g.ingredient, b.day, 0, b.delta
        FROM groups g JOIN boundaries b ON b.patient_id = g.patient_id
    )
    GROUP BY 1, 2, 3
),
with_status AS (
    SELECT *,
           sum(delta) OVER (PARTITION BY patient_id, ingredient ORDER BY day) > 0 AS inp,
           min(CASE WHEN added > 0 THEN day END) OVER (PARTITION BY patient_id, ingredient) AS first_day
    FROM event_days
),
-- Keep events from the first fill on. len = days until the next event
-- (open-ended after the last one).
events AS MATERIALIZED (
    SELECT patient_id, ingredient, day, added, inp,
           coalesce(lead(day) OVER w, day + 1000000) - day AS len,
           row_number() OVER w AS rn
    FROM with_status
    WHERE day >= first_day
    WINDOW w AS (PARTITION BY patient_id, ingredient ORDER BY day)
),
-- Rule 8, one row per event. Columns describe the event's segment:
--   era         era number after today's fills
--   gap_added   uncovered days folded into the era when a fill joins it
--   used        days of supply used during the segment
--   on_hand     supply left at the end of the segment
--   run         uncovered days since supply last ran out, at the end of the segment
--   last_added  supply dispensed on the most recent fill day (sets the grace window)
-- "stock" below is the supply on hand after today's fills, capped at 90 days.
walk (patient_id, ingredient, rn, day, added, era, gap_added, used, on_hand, run, last_added) AS (
    SELECT patient_id, ingredient, rn, day, added, 1, 0,
           CASE WHEN inp THEN 0 ELSE min(min(added, 90), len) END,
           min(added, 90) - CASE WHEN inp THEN 0 ELSE min(min(added, 90), len) END,
           CASE WHEN inp THEN 0 ELSE max(len - min(added, 90), 0) END,
           added
    FROM events WHERE rn = 1
    UNION ALL
    SELECT e.patient_id, e.ingredient, e.rn, e.day, e.added,
           -- a fill after more than max(30, last_added / 2) uncovered days starts a new era
           w.era + (e.added > 0 AND w.run > max(30, w.last_added / 2)),
           CASE WHEN e.added > 0 AND w.run <= max(30, w.last_added / 2) THEN w.run ELSE 0 END,
           -- used: supply used in this segment (none while inpatient)
           CASE WHEN e.inp THEN 0 ELSE min(min(w.on_hand + e.added, 90), e.len) END,
           min(w.on_hand + e.added, 90)
               - CASE WHEN e.inp THEN 0 ELSE min(min(w.on_hand + e.added, 90), e.len) END,
           CASE WHEN e.added > 0 THEN 0 ELSE w.run END
               + CASE WHEN e.inp THEN 0 ELSE e.len - min(min(w.on_hand + e.added, 90), e.len) END,
           CASE WHEN e.added > 0 THEN e.added ELSE w.last_added END
    FROM walk w
    JOIN events e
      ON e.patient_id = w.patient_id AND e.ingredient = w.ingredient AND e.rn = w.rn + 1
)
SELECT patient_id,
       ingredient,
       date(min(CASE WHEN added > 0 THEN day END) + 0.5) AS era_start,
       date(max(CASE WHEN used > 0 THEN day + used - 1 END) + 0.5) AS era_end,
       sum(added) AS total_days_supplied,
       sum(gap_added) AS gap_days
FROM walk
GROUP BY patient_id, ingredient, era
ORDER BY patient_id, ingredient, era_start;
SQL
