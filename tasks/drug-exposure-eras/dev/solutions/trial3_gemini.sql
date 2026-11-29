WITH RECURSIVE
dedup AS (
    SELECT patient_id, trim(product_name) AS prod, substr(fill_date, 1, 10) AS dt, days_supply, rx_number, claim_status
    FROM drug_fills
    WHERE days_supply > 0
    GROUP BY patient_id, prod COLLATE NOCASE, dt, days_supply, rx_number, claim_status
),
paid AS (
    SELECT patient_id, prod, dt, days_supply
    FROM dedup
    GROUP BY patient_id, rx_number, dt, days_supply
    HAVING sum(CASE WHEN claim_status = 'PAID' THEN 1 ELSE 0 END) = 1
       AND sum(CASE WHEN claim_status = 'REVERSED' THEN 1 ELSE 0 END) = 0
),
ing_fills AS (
    SELECT p.patient_id, pi.ingredient, p.dt, sum(p.days_supply) AS days_supply
    FROM paid p
    JOIN product_ingredients pi ON trim(pi.product_name) = p.prod COLLATE NOCASE
    GROUP BY p.patient_id, pi.ingredient, p.dt
),
raw_stays AS (
    SELECT patient_id, substr(admit_date, 1, 10) AS adm, substr(discharge_date, 1, 10) AS dis
    FROM inpatient_stays
),
marked_stays AS (
    SELECT patient_id, adm, dis,
           max(dis) OVER (
               PARTITION BY patient_id 
               ORDER BY adm, dis 
               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
           ) AS prev_max_dis
    FROM raw_stays
),
grouped_stays AS (
    SELECT patient_id, adm, dis,
           sum(CASE WHEN prev_max_dis IS NULL OR adm > date(prev_max_dis, '+1 day') THEN 1 ELSE 0 END) OVER (
               PARTITION BY patient_id 
               ORDER BY adm, dis 
               ROWS UNBOUNDED PRECEDING
           ) AS grp
    FROM marked_stays
),
merged_stays AS (
    SELECT patient_id, min(adm) AS adm, max(dis) AS dis,
           CAST(julianday(max(dis)) - julianday(min(adm)) + 1 AS INTEGER) AS stay_len
    FROM grouped_stays
    GROUP BY patient_id, grp
),
stays_with_cum AS (
    SELECT patient_id, adm, dis, stay_len,
           coalesce(sum(stay_len) OVER (
               PARTITION BY patient_id 
               ORDER BY adm 
               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
           ), 0) AS cum_prev_days,
           CAST(julianday(adm) - julianday('1970-01-01') AS INTEGER) - coalesce(sum(stay_len) OVER (
               PARTITION BY patient_id 
               ORDER BY adm 
               ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
           ), 0) AS stay_outpatient_split
    FROM merged_stays
),
fills_eff AS (
    SELECT f.patient_id, f.ingredient, f.dt, f.days_supply,
           CASE WHEN s_in.adm IS NOT NULL THEN date(s_in.dis, '+1 day') ELSE f.dt END AS eff_dt
    FROM ing_fills f
    LEFT JOIN merged_stays s_in ON s_in.patient_id = f.patient_id AND f.dt >= s_in.adm AND f.dt <= s_in.dis
),
fills_opt AS (
    SELECT f.patient_id, f.ingredient, f.dt, f.days_supply,
           CAST(julianday(f.eff_dt) - julianday('1970-01-01') AS INTEGER) - coalesce((
               SELECT sum(s.stay_len) FROM merged_stays s WHERE s.patient_id = f.patient_id AND s.dis < f.eff_dt
           ), 0) AS opt_idx
    FROM fills_eff f
),
fills_grouped AS (
    SELECT patient_id, ingredient, opt_idx,
           min(dt) AS fill_date,
           sum(days_supply) AS days_supply
    FROM fills_opt
    GROUP BY patient_id, ingredient, opt_idx
),
fills_ordered AS (
    SELECT patient_id, ingredient, opt_idx, fill_date, days_supply,
           row_number() OVER (PARTITION BY patient_id, ingredient ORDER BY opt_idx) AS rn,
           count(*) OVER (PARTITION BY patient_id, ingredient) AS max_rn
    FROM fills_grouped
),
rec AS (
    SELECT patient_id, ingredient, rn, max_rn,
           fill_date AS era_start,
           opt_idx + days_supply - 1 AS covered_until,
           days_supply AS total_days_supplied,
           0 AS gap_days,
           NULL AS emit_era_start,
           NULL AS emit_covered_until,
           NULL AS emit_total_days,
           NULL AS emit_gap_days
    FROM fills_ordered
    WHERE rn = 1

    UNION ALL

    SELECT f.patient_id, f.ingredient, f.rn, f.max_rn,
           CASE 
               WHEN f.opt_idx - r.covered_until - 1 > 30 THEN f.fill_date
               ELSE r.era_start 
           END,
           CASE 
               WHEN f.opt_idx <= r.covered_until THEN r.covered_until + f.days_supply
               ELSE f.opt_idx + f.days_supply - 1 
           END,
           CASE 
               WHEN f.opt_idx - r.covered_until - 1 > 30 THEN f.days_supply
               ELSE r.total_days_supplied + f.days_supply 
           END,
           CASE 
               WHEN f.opt_idx - r.covered_until - 1 > 30 THEN 0
               WHEN f.opt_idx <= r.covered_until THEN r.gap_days
               ELSE r.gap_days + (f.opt_idx - r.covered_until - 1)
           END,
           CASE 
               WHEN f.opt_idx - r.covered_until - 1 > 30 THEN r.era_start
               ELSE NULL 
           END,
           CASE 
               WHEN f.opt_idx - r.covered_until - 1 > 30 THEN r.covered_until
               ELSE NULL 
           END,
           CASE 
               WHEN f.opt_idx - r.covered_until - 1 > 30 THEN r.total_days_supplied
               ELSE NULL 
           END,
           CASE 
               WHEN f.opt_idx - r.covered_until - 1 > 30 THEN r.gap_days
               ELSE NULL 
           END
    FROM rec r
    JOIN fills_ordered f ON f.patient_id = r.patient_id AND f.ingredient = r.ingredient AND f.rn = r.rn + 1
),
all_eras AS (
    SELECT patient_id, ingredient, emit_era_start AS era_start, emit_covered_until AS covered_until,
           emit_total_days AS total_days_supplied, emit_gap_days AS gap_days
    FROM rec
    WHERE emit_era_start IS NOT NULL

    UNION ALL

    SELECT patient_id, ingredient, era_start, covered_until, total_days_supplied, gap_days
    FROM rec
    WHERE rn = max_rn
)
SELECT e.patient_id, e.ingredient, e.era_start,
       date('1970-01-01', '+' || (e.covered_until + coalesce((
           SELECT sum(s.stay_len)
           FROM stays_with_cum s
           WHERE s.patient_id = e.patient_id AND s.stay_outpatient_split <= e.covered_until
       ), 0)) || ' days') AS era_end,
       e.total_days_supplied,
       e.gap_days
FROM all_eras e
