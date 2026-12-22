# Domiciliary Mobility & Functional Risk Pipeline (MVP)

> **Governance & Synthetic Data Notice:** All schemas, records, and clinical examples in this repository use **100% synthetic data** created for educational and portfolio demonstration. This pipeline demonstrates operational data quality checks and longitudinal mobility review signals; it does not perform automated clinical diagnosis or replace professional clinical judgement. Designed in alignment with UK GDPR data minimisation principles, the Data Protection Act 2018, and the Caldicott Principles.

---

## 1. Clinical & Operational Context

In community domiciliary care, rotating shift schedules and workforce turnover frequently fragment longitudinal visibility into subtle functional decline. Isolated visit observations—such as increased difficulty rising from a chair, new reliance on household furniture for support, or emerging fear of falling—often remain buried in brief narrative notes until a crisis or fall occurs.

Informed by functional assessment principles from the **Sitting-Rising Test (SRT)** (Brito et al., 2012) and UK community physiotherapy practice, this pipeline structures routine, non-clinical care worker observations into a deterministic longitudinal trajectory signal (`0`–`10`) to support early community review and functional preservation.

---

## 2. Architecture & Separation of Concerns

The pipeline enforces a three-entity normalised relational model (`DATA_DICTIONARY.md`) with strict scope boundaries:

1. **`patient_user`**: Baseline synthetic service user context (`patient_user_id`, `date_of_birth`, `baseline_mobility_status`).
2. **`carer_observation_notes`**: Discrete point-of-care visit observations (`sit_to_stand_attempts`, `furniture_reliance_flag`, `walk_confidence_score`, `behaviour_fear_change`) alongside temporal logs (`visit_timestamp`, `ingestion_timestamp`) to support offline-first rural synchronisation. Free-text `care_notes` are strictly isolated from mathematical risk scoring.
3. **`trajectory_score`**: System-computed longitudinal output (`decline_score` on a `0`–`10` integer scale) mapped to operational review tiers:
   - **`Green` (`0`–`3`)**: Prevention, maintaining daily routine and independence.
   - **`Amber` (`4`–`7`)**: Structured monitoring and early community physiotherapy review.
   - **`Red` (`8`–`10`)**: Priority in-person physiotherapeutic assessment and targeted intervention.

---

## 3. Data Quality & Longitudinal Controls

- **Schema & Domain Validation (`validate_observations`)**: Enforces primary key uniqueness, foreign key referential integrity, chronological consistency (`ingestion_timestamp >= visit_timestamp`), and numerical domain bounds (`sit_to_stand_attempts` in `[0, 10]`, `walk_confidence_score` in `[1, 5]`). Anomalous records are routed to a quarantine log rather than distorting downstream scores.
- **Patient-Specific Rolling Median Imputation**: Missing numerical metrics are imputed strictly from historical observations of the same `patient_user_id`, capped at **two consecutive visits** before triggering a mandatory administrative and clinical review flag.
- **Semantic Standardisation**: Reference concepts are mapped to **SNOMED-CT** identifiers (e.g., `282771004` *Difficulty transferring*, `225059002` *Fear of falling*) in `DATA_DICTIONARY.md`.

---

## 4. SQL & Database Layer (PostgreSQL-Compatible)

- **`schema.sql`**: PostgreSQL-compatible DDL defining `patient_user`, `carer_observation_notes`, and `trajectory_score`, with foreign keys (`ON DELETE RESTRICT`), domain `CHECK` constraints, timestamp ordering checks, and query indexes.
- **`analytics.sql`**: Analytical SQL queries using CTEs, joins, and window functions (`ROW_NUMBER`, `LAG`, rolling `AVG`, and `FILTER` aggregates) for latest risk triage, longitudinal mobility deltas, and offline-first ingestion synchronisation audits.

---

## 5. Repository Structure

- `.gitignore` — Ignores local artefacts such as `__pycache__/`.
- `DATA_DICTIONARY.md` — Relational schema, constraints, quality rules & SNOMED-CT mapping.
- `pipeline_mvp.py` — Synthetic data generator, validation/quarantine & 0–10 trajectory scorer.
- `test_pipeline.py` — Unit tests for validation, quarantine & score bounds.
- `schema.sql` — PostgreSQL-compatible DDL for the three-entity model.
- `analytics.sql` — Analytical SQL queries (CTEs, joins & window functions).
- `README.md` — Project overview, governance scope & execution instructions.

---

## 6. Verification & Execution

Run the unit test suite from the repository root:

    python -m unittest test_pipeline.py -v

---

## 7. Governance & Synthetic Data Notice

This repository uses 100% synthetic, non-clinical data for demonstration and portfolio purposes only. It does not provide medical advice, clinical diagnosis, or triage, and is not validated for deployment in live domiciliary care or NHS/UK GDPR production environments.

## 8. Academic Context

This repository is an independent portfolio implementation developed with 100% synthetic, non-clinical data following coursework for IIDS69011 at The University of Manchester. No university handouts, slides, assessment briefs, or submitted workbook files are included.

## 9. Limitations & Next Steps

- **Scoring & weighting:** Trajectory weights and thresholds are demonstration parameters rather than clinically validated rules; `decline_score` is only conceptually inspired by the Sitting-Rising Test (Brito et al., 2012) and is not an equivalent clinical measure.
- **Data profiling & schema contract:** Synthetic exports (`export_samples.py`) should remain strictly aligned to the actual functions and columns defined in `pipeline_mvp.py` and `schema.sql`, with explicit checks for missingness, quarantine records, and UK English naming (`behaviour_fear_change`).
- **Future iterations:** Sub-categories under `Amber`, deeper trade-off comparisons against alternative storage engines, and real-world deployment controls (RBAC, encryption, retention, audit logs, and DPIA) remain planned follow-up work rather than completed production guarantees.