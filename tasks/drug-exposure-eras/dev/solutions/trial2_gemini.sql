WITH RECURSIVE
inpatient_days(patient_id, d, max_d) AS (
    SELECT patient_id, SUBSTR(TRIM(admit_date), 1, 10), SUBSTR(TRIM(discharge_date), 1, 10)
    FROM inpatient_stays
    WHERE SUBSTR(TRIM(admit_date), 1, 10) <= SUBSTR(TRIM(discharge_date), 1, 10)
    UNION ALL
    SELECT patient_id, DATE(d, '+1 day'), max_d
    FROM inpatient_days
    WHERE d < max_d
),
distinct_inp AS (
    SELECT DISTINCT patient_id, d AS inp_date
    FROM inpatient_days
),
clean_distinct AS (
    SELECT DISTINCT
        patient_id,
        LOWER(TRIM(product_name)) AS norm_prod,
        SUBSTR(TRIM(fill_date), 1, 10) AS fill_date,
        days_supply,
        rx_number,
        claim_status
    FROM drug_fills
    WHERE days_supply > 0 AND days_supply IS NOT NULL
),
reversed AS (
    SELECT DISTINCT patient_id, rx_number, fill_date, days_supply
    FROM clean_distinct
    WHERE claim_status = 'REVERSED'
),
paid AS (
    SELECT p.patient_id, p.norm_prod, p.fill_date, p.days_supply
    FROM clean_distinct p
    LEFT JOIN reversed r
      ON p.patient_id = r.patient_id
     AND p.rx_number = r.rx_number
     AND p.fill_date = r.fill_date
     AND p.days_supply = r.days_supply
    WHERE p.claim_status = 'PAID'
      AND r.patient_id IS NULL
),
mapped AS (
    SELECT p.patient_id, pi.ingredient, p.fill_date, SUM(p.days_supply) AS days_supply
    FROM paid p
    JOIN product_ingredients pi
      ON p.norm_prod = LOWER(TRIM(pi.product_name))
    GROUP BY p.patient_id, pi.ingredient, p.fill_date
),
pair_bounds AS (
    SELECT patient_id, ingredient, MIN(fill_date) AS min_d, MAX(fill_date) AS max_d
    FROM mapped
    GROUP BY patient_id, ingredient
),
walk(patient_id, ingredient, d, max_d, supply, uncovered, era_id, era_gap_days, fill_s, is_cov) AS (
    SELECT
        b.patient_id,
        b.ingredient,
        b.min_d,
        b.max_d,
        CASE
            WHEN inp.patient_id IS NOT NULL THEN m.days_supply
            ELSE m.days_supply - 1
        END AS supply,
        0 AS uncovered,
        1 AS era_id,
        0 AS era_gap_days,
        m.days_supply AS fill_s,
        CASE
            WHEN inp.patient_id IS NOT NULL THEN 0
            ELSE 1
        END AS is_cov
    FROM pair_bounds b
    JOIN mapped m
      ON m.patient_id = b.patient_id
     AND m.ingredient = b.ingredient
     AND m.fill_date = b.min_d
    LEFT JOIN distinct_inp inp
      ON inp.patient_id = b.patient_id
     AND inp.inp_date = b.min_d

    UNION ALL

    SELECT
        w.patient_id,
        w.ingredient,
        DATE(w.d, '+1 day') AS d,
        w.max_d,
        -- supply
        CASE
            WHEN inp.patient_id IS NOT NULL THEN w.supply + COALESCE(m.days_supply, 0)
            WHEN (w.supply + COALESCE(m.days_supply, 0)) > 0 THEN (w.supply + COALESCE(m.days_supply, 0)) - 1
            ELSE 0
        END AS supply,
        -- uncovered
        CASE
            WHEN inp.patient_id IS NOT NULL THEN
                CASE WHEN COALESCE(m.days_supply, 0) > 0 THEN 0 ELSE w.uncovered END
            WHEN (w.supply + COALESCE(m.days_supply, 0)) > 0 THEN 0
            ELSE w.uncovered + 1
        END AS uncovered,
        -- era_id
        CASE
            WHEN COALESCE(m.days_supply, 0) > 0 AND w.supply = 0 AND w.uncovered > 30 THEN w.era_id + 1
            ELSE w.era_id
        END AS era_id,
        -- era_gap_days
        CASE
            WHEN COALESCE(m.days_supply, 0) > 0 AND w.supply = 0 AND w.uncovered > 30 THEN 0
            WHEN COALESCE(m.days_supply, 0) > 0 THEN w.era_gap_days + w.uncovered
            ELSE w.era_gap_days
        END AS era_gap_days,
        -- fill_s
        COALESCE(m.days_supply, 0) AS fill_s,
        -- is_cov
        CASE
            WHEN inp.patient_id IS NOT NULL THEN 0
            WHEN (w.supply + COALESCE(m.days_supply, 0)) > 0 THEN 1
            ELSE 0
        END AS is_cov
    FROM walk w
    LEFT JOIN mapped m
      ON m.patient_id = w.patient_id
     AND m.ingredient = w.ingredient
     AND m.fill_date = DATE(w.d, '+1 day')
    LEFT JOIN distinct_inp inp
      ON inp.patient_id = w.patient_id
     AND inp.inp_date = DATE(w.d, '+1 day')
    WHERE w.d < w.max_d OR w.supply > 0
)
SELECT
    patient_id,
    ingredient,
    MIN(CASE WHEN fill_s > 0 THEN d END) AS era_start,
    MAX(CASE WHEN is_cov = 1 THEN d END) AS era_end,
    SUM(fill_s) AS total_days_supplied,
    MAX(era_gap_days) AS gap_days
FROM walk
GROUP BY patient_id, ingredient, era_id
ORDER BY patient_id, ingredient, era_start;
