-- Reference SQL for the drug-exposure-eras task.
-- Days are handled as integer day numbers: CAST(julianday(date) AS INTEGER).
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
bounds AS (
    SELECT patient_id, ingredient, min(day) AS first_day, max(day) AS last_fill
    FROM dispensed GROUP BY 1, 2
),
-- Rule 9: expand stays into individual inpatient days.
stay_days (patient_id, day, last_day) AS (
    SELECT patient_id,
           CAST(julianday(admit_date) AS INTEGER),
           CAST(julianday(discharge_date) AS INTEGER)
    FROM inpatient_stays
    UNION ALL
    SELECT patient_id, day + 1, last_day FROM stay_days WHERE day < last_day
),
inpatient AS MATERIALIZED (
    SELECT DISTINCT patient_id, day FROM stay_days
),
-- Rule 8: walk each timeline one day at a time.
-- State after each day: on_hand, uncovered run, era number.
-- covered = 1 when a day of supply was used; gap_added = uncovered days
-- folded into the era when a fill joins it.
walk (patient_id, ingredient, last_fill, day, added, on_hand, run, era, covered, gap_added) AS (
    SELECT b.patient_id, b.ingredient, b.last_fill, b.first_day, d.added,
           d.added - (i.day IS NULL),
           0, 1, (i.day IS NULL), 0
    FROM bounds b
    JOIN dispensed d ON d.patient_id = b.patient_id AND d.ingredient = b.ingredient AND d.day = b.first_day
    LEFT JOIN inpatient i ON i.patient_id = b.patient_id AND i.day = b.first_day
    UNION ALL
    SELECT w.patient_id, w.ingredient, w.last_fill, w.day + 1, coalesce(d.added, 0),
           -- on_hand after today: add today's fills, use one day unless inpatient
           w.on_hand + coalesce(d.added, 0)
               - (i.day IS NULL AND w.on_hand + coalesce(d.added, 0) > 0),
           -- uncovered run after today (a fill resets it)
           CASE WHEN d.added IS NOT NULL THEN 0 ELSE w.run END
               + (i.day IS NULL AND w.on_hand + coalesce(d.added, 0) = 0),
           -- a fill after more than 30 uncovered days starts a new era
           w.era + (d.added IS NOT NULL AND w.on_hand = 0 AND w.run > 30),
           (i.day IS NULL AND w.on_hand + coalesce(d.added, 0) > 0),
           CASE WHEN d.added IS NOT NULL AND NOT (w.on_hand = 0 AND w.run > 30) THEN w.run ELSE 0 END
    FROM walk w
    LEFT JOIN dispensed d
      ON d.patient_id = w.patient_id AND d.ingredient = w.ingredient AND d.day = w.day + 1
    LEFT JOIN inpatient i
      ON i.patient_id = w.patient_id AND i.day = w.day + 1
    WHERE w.day < w.last_fill OR w.on_hand > 0
)
SELECT patient_id,
       ingredient,
       date(min(CASE WHEN added > 0 THEN day END) + 0.5) AS era_start,
       date(max(CASE WHEN covered THEN day END) + 0.5) AS era_end,
       sum(added) AS total_days_supplied,
       sum(gap_added) AS gap_days
FROM walk
GROUP BY patient_id, ingredient, era
ORDER BY patient_id, ingredient, era_start;
