-- Initial PostgreSQL DDL schema aligned with the three-entity MVP model.
-- Governance Notice: 100% synthetic data for educational and portfolio demonstration.
-- Supports operational data quality checks; does not perform automated clinical diagnosis.

CREATE TABLE IF NOT EXISTS patient_user (
    patient_user_id          VARCHAR(32) PRIMARY KEY,
    date_of_birth            DATE NOT NULL,
    baseline_mobility_status VARCHAR(32) NOT NULL,
    created_at               TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS carer_observation_notes (
    note_id                 VARCHAR(32) PRIMARY KEY,
    patient_user_id         VARCHAR(32) NOT NULL,
    carer_id                VARCHAR(32) NOT NULL,
    visit_timestamp         TIMESTAMPTZ NOT NULL,
    ingestion_timestamp     TIMESTAMPTZ NOT NULL,
    care_notes              TEXT NOT NULL,
    sit_to_stand_attempts   INTEGER,
    furniture_reliance_flag BOOLEAN NOT NULL,
    walk_confidence_score   INTEGER,
    behaviour_fear_change    VARCHAR(64) NOT NULL, -- Mirrors pipeline_mvp.py field name

    CONSTRAINT fk_obs_patient
        FOREIGN KEY (patient_user_id)
        REFERENCES patient_user (patient_user_id)
        ON DELETE RESTRICT,

    CONSTRAINT chk_obs_timestamps
        CHECK (ingestion_timestamp >= visit_timestamp),

    CONSTRAINT chk_sit_to_stand_range
        CHECK (sit_to_stand_attempts IS NULL OR sit_to_stand_attempts BETWEEN 0 AND 10),

    CONSTRAINT chk_walk_confidence_range
        CHECK (walk_confidence_score IS NULL OR walk_confidence_score BETWEEN 1 AND 5)
);

CREATE TABLE IF NOT EXISTS trajectory_score (
    trajectory_id          BIGSERIAL PRIMARY KEY,
    patient_user_id        VARCHAR(32) NOT NULL,
    calculated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    decline_score          INTEGER NOT NULL,
    functional_risk_status VARCHAR(16) NOT NULL,

    CONSTRAINT fk_score_patient
        FOREIGN KEY (patient_user_id)
        REFERENCES patient_user (patient_user_id)
        ON DELETE RESTRICT,

    CONSTRAINT chk_decline_score_range
        CHECK (decline_score BETWEEN 0 AND 10),

    CONSTRAINT chk_risk_tier
        CHECK (functional_risk_status IN ('Green', 'Amber', 'Red'))
);

CREATE INDEX IF NOT EXISTS idx_obs_patient_visit
    ON carer_observation_notes (patient_user_id, visit_timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_score_patient_calc
    ON trajectory_score (patient_user_id, calculated_at DESC);

