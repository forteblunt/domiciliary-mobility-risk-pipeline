-- Analytical queries for the domiciliary mobility risk pipeline (PostgreSQL-compatible).
-- Governance Notice: 100% synthetic data for educational and portfolio demonstration.
-- Supports operational review signals; does not perform automated clinical diagnosis.

-- 1. Latest trajectory score per service user with operational review tier.
WITH latest_scores AS (
    SELECT
        patient_user_id,
        decline_score,
        functional_risk_status,
        calculated_at,
        ROW_NUMBER() OVER (
            PARTITION BY patient_user_id
            ORDER BY calculated_at DESC, trajectory_id DESC
        ) AS row_num
    FROM trajectory_score
)
SELECT
    pu.patient_user_id,
    pu.baseline_mobility_status,
    ls.decline_score,
    ls.functional_risk_status,
    ls.calculated_at
FROM patient_user AS pu
LEFT JOIN latest_scores AS ls
    ON ls.patient_user_id = pu.patient_user_id
   AND ls.row_num = 1
ORDER BY
    CASE ls.functional_risk_status
        WHEN 'Red' THEN 1
        WHEN 'Amber' THEN 2
        WHEN 'Green' THEN 3
        ELSE 4
    END,
    ls.decline_score DESC NULLS LAST;

-- 2. Longitudinal mobility window (visit-to-visit confidence and sit-to-stand delta).
WITH ordered_observations AS (
    SELECT
        patient_user_id,
        note_id,
        visit_timestamp,
        ingestion_timestamp,
        sit_to_stand_attempts,
        walk_confidence_score,
        furniture_reliance_flag,
        LAG(walk_confidence_score) OVER (
            PARTITION BY patient_user_id
            ORDER BY visit_timestamp
        ) AS previous_walk_confidence_score,
        AVG(walk_confidence_score) OVER (
            PARTITION BY patient_user_id
            ORDER BY visit_timestamp
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ) AS rolling_3_visit_confidence_avg
    FROM carer_observation_notes
)
SELECT
    patient_user_id,
    note_id,
    visit_timestamp,
    walk_confidence_score,
    previous_walk_confidence_score,
    (walk_confidence_score - previous_walk_confidence_score) AS confidence_delta,
    ROUND(rolling_3_visit_confidence_avg::numeric, 2) AS rolling_3_visit_confidence_avg,
    furniture_reliance_flag,
    EXTRACT(EPOCH FROM (ingestion_timestamp - visit_timestamp)) / 3600.0 AS ingestion_lag_hours
FROM ordered_observations
ORDER BY patient_user_id, visit_timestamp DESC;

-- 3. Ingestion synchronisation audit (detecting delayed offline-first uploads).
SELECT
    patient_user_id,
    COUNT(*) AS total_observations,
    COUNT(*) FILTER (
        WHERE ingestion_timestamp - visit_timestamp > INTERVAL '24 hours'
    ) AS delayed_uploads_over_24h,
    ROUND(
        AVG(EXTRACT(EPOCH FROM (ingestion_timestamp - visit_timestamp)) / 3600.0)::numeric,
        2
    ) AS avg_ingestion_lag_hours
FROM carer_observation_notes
GROUP BY patient_user_id
HAVING COUNT(*) FILTER (
    WHERE ingestion_timestamp - visit_timestamp > INTERVAL '24 hours'
) > 0
ORDER BY delayed_uploads_over_24h DESC, avg_ingestion_lag_hours DESC;
