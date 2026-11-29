WITH cleaned_fills AS (
    SELECT DISTINCT
        f.patient_id,
        LOWER(TRIM(f.product_name)) AS cleaned_product_name,
        date(TRIM(f.fill_date)) AS fill_date,
        f.days_supply
    FROM drug_fills f
    WHERE f.days_supply IS NOT NULL AND f.days_supply > 0
),
ingredient_fills AS (
    SELECT
        cf.patient_id,
        pi.ingredient,
        cf.fill_date,
        cf.days_supply,
        ROW_NUMBER() OVER (
            PARTITION BY cf.patient_id, pi.ingredient
            ORDER BY cf.fill_date, cf.days_supply, cf.cleaned_product_name
        ) AS rn
    FROM cleaned_fills cf
    JOIN (
        SELECT DISTINCT
            LOWER(TRIM(product_name)) AS cleaned_product_name,
            ingredient
        FROM product_ingredients
    ) pi
        ON cf.cleaned_product_name = pi.cleaned_product_name
),
recursive_eras AS (
    SELECT
        patient_id,
        ingredient,
        rn,
        1 AS era_num,
        fill_date AS era_start,
        date(fill_date, '+' || (days_supply - 1) || ' days') AS era_end,
        days_supply AS total_days_supplied,
        0 AS gap_days
    FROM ingredient_fills
    WHERE rn = 1

    UNION ALL

    SELECT
        curr.patient_id,
        curr.ingredient,
        curr.rn,
        CASE
            WHEN (CASE WHEN curr.fill_date <= prev.era_end THEN 0
                       ELSE CAST(ROUND(julianday(curr.fill_date) - julianday(prev.era_end)) AS INTEGER) - 1
                  END) <= 30 THEN prev.era_num
            ELSE prev.era_num + 1
        END AS era_num,
        CASE
            WHEN (CASE WHEN curr.fill_date <= prev.era_end THEN 0
                       ELSE CAST(ROUND(julianday(curr.fill_date) - julianday(prev.era_end)) AS INTEGER) - 1
                  END) <= 30 THEN prev.era_start
            ELSE curr.fill_date
        END AS era_start,
        CASE
            WHEN (CASE WHEN curr.fill_date <= prev.era_end THEN 0
                       ELSE CAST(ROUND(julianday(curr.fill_date) - julianday(prev.era_end)) AS INTEGER) - 1
                  END) <= 30 THEN
                CASE
                    WHEN curr.fill_date <= prev.era_end THEN date(prev.era_end, '+' || curr.days_supply || ' days')
                    ELSE date(curr.fill_date, '+' || (curr.days_supply - 1) || ' days')
                END
            ELSE date(curr.fill_date, '+' || (curr.days_supply - 1) || ' days')
        END AS era_end,
        CASE
            WHEN (CASE WHEN curr.fill_date <= prev.era_end THEN 0
                       ELSE CAST(ROUND(julianday(curr.fill_date) - julianday(prev.era_end)) AS INTEGER) - 1
                  END) <= 30 THEN prev.total_days_supplied + curr.days_supply
            ELSE curr.days_supply
        END AS total_days_supplied,
        CASE
            WHEN (CASE WHEN curr.fill_date <= prev.era_end THEN 0
                       ELSE CAST(ROUND(julianday(curr.fill_date) - julianday(prev.era_end)) AS INTEGER) - 1
                  END) <= 30 THEN prev.gap_days + (CASE WHEN curr.fill_date <= prev.era_end THEN 0
                                                        ELSE CAST(ROUND(julianday(curr.fill_date) - julianday(prev.era_end)) AS INTEGER) - 1
                                                   END)
            ELSE 0
        END AS gap_days
    FROM recursive_eras prev
    JOIN ingredient_fills curr
        ON curr.patient_id = prev.patient_id
       AND curr.ingredient = prev.ingredient
       AND curr.rn = prev.rn + 1
),
ranked_eras AS (
    SELECT
        patient_id,
        ingredient,
        era_start,
        era_end,
        total_days_supplied,
        gap_days,
        ROW_NUMBER() OVER (
            PARTITION BY patient_id, ingredient, era_num
            ORDER BY rn DESC
        ) AS era_rn
    FROM recursive_eras
)
SELECT
    patient_id,
    ingredient,
    era_start,
    era_end,
    total_days_supplied,
    gap_days
FROM ranked_eras
WHERE era_rn = 1;
