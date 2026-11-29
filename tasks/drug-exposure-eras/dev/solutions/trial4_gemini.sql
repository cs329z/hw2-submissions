WITH RECURSIVE
clean_prod AS MATERIALIZED (
    SELECT DISTINCT TRIM(product_name) AS prod_name, ingredient
    FROM product_ingredients
),
cleaned_fills AS MATERIALIZED (
    SELECT DISTINCT
        df.patient_id,
        df.rx_number,
        substr(df.fill_date, 1, 10) AS fdate,
        df.days_supply,
        TRIM(df.product_name) AS prod_name,
        df.claim_status
    FROM drug_fills df
    WHERE df.days_supply > 0
),
paid AS MATERIALIZED (
    SELECT patient_id, rx_number, fdate, days_supply, prod_name
    FROM cleaned_fills WHERE claim_status = 'PAID'
),
reversed AS MATERIALIZED (
    SELECT DISTINCT patient_id, rx_number, fdate, days_supply
    FROM cleaned_fills WHERE claim_status = 'REVERSED'
),
valid_fills AS MATERIALIZED (
    SELECT p.patient_id, cp.ingredient, p.fdate, sum(p.days_supply) AS S
    FROM paid p
    JOIN clean_prod cp ON cp.prod_name = p.prod_name COLLATE NOCASE
    LEFT JOIN reversed r
      ON r.patient_id = p.patient_id
     AND r.rx_number = p.rx_number
     AND r.fdate = p.fdate
     AND r.days_supply = p.days_supply
    WHERE r.patient_id IS NULL
    GROUP BY p.patient_id, cp.ingredient, p.fdate
),
stay_days(patient_id, stay_date, discharge_date) AS (
    SELECT patient_id, admit_date, discharge_date FROM inpatient_stays
    UNION ALL
    SELECT patient_id, date(stay_date, '+1 day'), discharge_date FROM stay_days WHERE stay_date < discharge_date
),
distinct_stays AS MATERIALIZED (
    SELECT DISTINCT patient_id, stay_date FROM stay_days
),
ranked_fills AS MATERIALIZED (
    SELECT
        patient_id,
        ingredient,
        fdate,
        S,
        ROW_NUMBER() OVER (PARTITION BY patient_id, ingredient ORDER BY fdate) AS rn,
        COUNT(*) OVER (PARTITION BY patient_id, ingredient) AS total_fills,
        LEAD(fdate) OVER (PARTITION BY patient_id, ingredient ORDER BY fdate) AS next_fdate
    FROM valid_fills
),
fills_with_gap AS MATERIALIZED (
    SELECT
        rf.patient_id,
        rf.ingredient,
        rf.fdate,
        rf.S,
        rf.rn,
        rf.total_fills,
        rf.next_fdate,
        CASE
            WHEN rf.next_fdate IS NULL THEN 0
            ELSE (julianday(rf.next_fdate) - julianday(rf.fdate)) - (
                SELECT count(*)
                FROM distinct_stays ds
                WHERE ds.patient_id = rf.patient_id
                  AND ds.stay_date >= rf.fdate
                  AND ds.stay_date < rf.next_fdate
            )
        END AS elapsed_non_inpat
    FROM ranked_fills rf
),
era_walk(
    patient_id,
    ingredient,
    rn,
    total_fills,
    fdate,
    era_start,
    total_days_supplied,
    covered_days,
    supply_on_hand,
    grace_window,
    emit_era,
    emit_start,
    emit_end_fdate,
    emit_end_supply,
    emit_total_supplied,
    emit_covered_days
) AS (
    SELECT
        f.patient_id,
        f.ingredient,
        f.rn,
        f.total_fills,
        f.fdate,
        f.fdate AS era_start,
        f.S AS total_days_supplied,
        MIN(90, f.S) AS covered_days,
        MIN(90, f.S) AS supply_on_hand,
        MAX(30, f.S / 2) AS grace_window,
        CASE WHEN f.total_fills = 1 THEN 1 ELSE 0 END AS emit_era,
        f.fdate AS emit_start,
        f.fdate AS emit_end_fdate,
        MIN(90, f.S) AS emit_end_supply,
        f.S AS emit_total_supplied,
        MIN(90, f.S) AS emit_covered_days
    FROM fills_with_gap f
    WHERE f.rn = 1

    UNION ALL

    SELECT
        f_next.patient_id,
        f_next.ingredient,
        f_next.rn,
        f_next.total_fills,
        f_next.fdate,
        CASE
            WHEN (w.supply_on_hand - f_prev.elapsed_non_inpat) <= 0
             AND (f_prev.elapsed_non_inpat - w.supply_on_hand) > w.grace_window
            THEN f_next.fdate
            ELSE w.era_start
        END,
        CASE
            WHEN (w.supply_on_hand - f_prev.elapsed_non_inpat) <= 0
             AND (f_prev.elapsed_non_inpat - w.supply_on_hand) > w.grace_window
            THEN f_next.S
            ELSE w.total_days_supplied + f_next.S
        END,
        CASE
            WHEN (w.supply_on_hand - f_prev.elapsed_non_inpat) <= 0
             AND (f_prev.elapsed_non_inpat - w.supply_on_hand) > w.grace_window
            THEN MIN(90, f_next.S)
            ELSE w.covered_days + (MIN(90, MAX(0, w.supply_on_hand - f_prev.elapsed_non_inpat) + f_next.S) - MAX(0, w.supply_on_hand - f_prev.elapsed_non_inpat))
        END,
        CASE
            WHEN (w.supply_on_hand - f_prev.elapsed_non_inpat) <= 0
             AND (f_prev.elapsed_non_inpat - w.supply_on_hand) > w.grace_window
            THEN MIN(90, f_next.S)
            ELSE MIN(90, MAX(0, w.supply_on_hand - f_prev.elapsed_non_inpat) + f_next.S)
        END,
        MAX(30, f_next.S / 2),
        CASE
            WHEN (w.supply_on_hand - f_prev.elapsed_non_inpat) <= 0
             AND (f_prev.elapsed_non_inpat - w.supply_on_hand) > w.grace_window
            THEN 1
            WHEN f_next.rn = f_next.total_fills
            THEN 1
            ELSE 0
        END,
        CASE
            WHEN (w.supply_on_hand - f_prev.elapsed_non_inpat) <= 0
             AND (f_prev.elapsed_non_inpat - w.supply_on_hand) > w.grace_window
            THEN w.era_start
            ELSE w.era_start
        END,
        CASE
            WHEN (w.supply_on_hand - f_prev.elapsed_non_inpat) <= 0
             AND (f_prev.elapsed_non_inpat - w.supply_on_hand) > w.grace_window
            THEN f_prev.fdate
            ELSE f_next.fdate
        END,
        CASE
            WHEN (w.supply_on_hand - f_prev.elapsed_non_inpat) <= 0
             AND (f_prev.elapsed_non_inpat - w.supply_on_hand) > w.grace_window
            THEN w.supply_on_hand
            ELSE MIN(90, MAX(0, w.supply_on_hand - f_prev.elapsed_non_inpat) + f_next.S)
        END,
        CASE
            WHEN (w.supply_on_hand - f_prev.elapsed_non_inpat) <= 0
             AND (f_prev.elapsed_non_inpat - w.supply_on_hand) > w.grace_window
            THEN w.total_days_supplied
            ELSE w.total_days_supplied + f_next.S
        END,
        CASE
            WHEN (w.supply_on_hand - f_prev.elapsed_non_inpat) <= 0
             AND (f_prev.elapsed_non_inpat - w.supply_on_hand) > w.grace_window
            THEN w.covered_days
            ELSE w.covered_days + (MIN(90, MAX(0, w.supply_on_hand - f_prev.elapsed_non_inpat) + f_next.S) - MAX(0, w.supply_on_hand - f_prev.elapsed_non_inpat))
        END
    FROM era_walk w
    JOIN fills_with_gap f_prev
      ON f_prev.patient_id = w.patient_id
     AND f_prev.ingredient = w.ingredient
     AND f_prev.rn = w.rn
    JOIN fills_with_gap f_next
      ON f_next.patient_id = w.patient_id
     AND f_next.ingredient = w.ingredient
     AND f_next.rn = w.rn + 1
),
raw_eras AS MATERIALIZED (
    SELECT
        w.patient_id,
        w.ingredient,
        w.emit_start AS era_start,
        w.emit_end_fdate AS end_fdate,
        w.emit_end_supply AS end_supply,
        w.emit_total_supplied AS total_days_supplied,
        w.emit_covered_days AS covered_days,
        ROW_NUMBER() OVER () AS era_id
    FROM era_walk w
    WHERE w.emit_era = 1

    UNION ALL

    SELECT
        w.patient_id,
        w.ingredient,
        w.fdate AS era_start,
        w.fdate AS end_fdate,
        w.supply_on_hand AS end_supply,
        w.total_days_supplied,
        w.covered_days,
        ROW_NUMBER() OVER () + 1000000000 AS era_id
    FROM era_walk w
    JOIN fills_with_gap f_prev
      ON f_prev.patient_id = w.patient_id
     AND f_prev.ingredient = w.ingredient
     AND f_prev.rn = w.rn - 1
    WHERE w.rn = w.total_fills
      AND (
          SELECT (w_prev.supply_on_hand - f_prev.elapsed_non_inpat) <= 0
             AND (f_prev.elapsed_non_inpat - w_prev.supply_on_hand) > w_prev.grace_window
          FROM era_walk w_prev
          WHERE w_prev.patient_id = w.patient_id
            AND w_prev.ingredient = w.ingredient
            AND w_prev.rn = w.rn - 1
      )
),
expand(era_id, patient_id, end_fdate, end_supply, stays_count, is_done) AS (
    SELECT
        era_id,
        patient_id,
        end_fdate,
        end_supply,
        (
            SELECT count(*) FROM distinct_stays ds
            WHERE ds.patient_id = raw_eras.patient_id
              AND ds.stay_date >= raw_eras.end_fdate
              AND ds.stay_date <= date(raw_eras.end_fdate, '+' || (raw_eras.end_supply - 1) || ' days')
        ),
        CASE WHEN (
            SELECT count(*) FROM distinct_stays ds
            WHERE ds.patient_id = raw_eras.patient_id
              AND ds.stay_date >= raw_eras.end_fdate
              AND ds.stay_date <= date(raw_eras.end_fdate, '+' || (raw_eras.end_supply - 1) || ' days')
        ) = 0 THEN 1 ELSE 0 END
    FROM raw_eras

    UNION ALL

    SELECT
        e.era_id,
        e.patient_id,
        e.end_fdate,
        e.end_supply,
        (
            SELECT count(*) FROM distinct_stays ds
            WHERE ds.patient_id = e.patient_id
              AND ds.stay_date >= e.end_fdate
              AND ds.stay_date <= date(e.end_fdate, '+' || (e.end_supply - 1 + e.stays_count) || ' days')
        ),
        CASE WHEN (
            SELECT count(*) FROM distinct_stays ds
            WHERE ds.patient_id = e.patient_id
              AND ds.stay_date >= e.end_fdate
              AND ds.stay_date <= date(e.end_fdate, '+' || (e.end_supply - 1 + e.stays_count) || ' days')
        ) = e.stays_count THEN 1 ELSE 0 END
    FROM expand e
    WHERE e.is_done = 0
),
completed_expand AS MATERIALIZED (
    SELECT era_id, end_fdate, end_supply, stays_count
    FROM expand
    WHERE is_done = 1
),
final_eras AS (
    SELECT
        r.patient_id,
        r.ingredient,
        r.era_start,
        date(ce.end_fdate, '+' || (ce.end_supply - 1 + ce.stays_count) || ' days') AS era_end,
        r.total_days_supplied,
        CAST(
            (julianday(date(ce.end_fdate, '+' || (ce.end_supply - 1 + ce.stays_count) || ' days')) - julianday(r.era_start) + 1) - (
                SELECT count(*) FROM distinct_stays ds
                WHERE ds.patient_id = r.patient_id
                  AND ds.stay_date >= r.era_start
                  AND ds.stay_date <= date(ce.end_fdate, '+' || (ce.end_supply - 1 + ce.stays_count) || ' days')
            ) - r.covered_days AS INTEGER
        ) AS gap_days
    FROM raw_eras r
    JOIN completed_expand ce ON ce.era_id = r.era_id
)
SELECT patient_id, ingredient, era_start, era_end, total_days_supplied, gap_days
FROM final_eras;
