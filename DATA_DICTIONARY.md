# Data Dictionary — Domiciliary Mobility & Functional Risk Pipeline

> **Governance & Synthetic Data Notice:** All schemas, records, and clinical examples in this repository use 100% synthetic data designed for educational and portfolio demonstration. This pipeline supports operational data quality and longitudinal mobility review signals; it does not perform automated clinical diagnosis or replace professional judgement. Aligned with UK GDPR data minimisation principles and Caldicott awareness.

---

## 1. Entity Overview & Relationships

- **`patient_user` (1) -> (N) `carer_observation_notes`**: Each synthetic patient/service user record can have zero or many longitudinal domiciliary observation notes over time.
- **`patient_user` (1) -> (N) `trajectory_score`**: Each patient/service user record can have zero or many calculated functional trajectory assessments over time.

---

## 2. Table: `patient_user`

Stores baseline demographic and mobility context for synthetic service users.

| Field Name | Data Type | Key / Constraint | Allowed Values / Format | Description & Data Quality Rules |
| :--- | :--- | :--- | :--- | :--- |
| `patient_user_id` | `VARCHAR(15)` | `PRIMARY KEY`, `NOT NULL`, `UNIQUE` | e.g., `PU-000001` | Unique synthetic identifier for the service user; must not be null or duplicated. |
| `date_of_birth` | `DATE` | `NOT NULL` | `YYYY-MM-DD` | Synthetic date of birth; must not be in the future and must yield a plausible adult age (`>= 18`). In real-world UK GDPR deployments, evaluate deriving age bands rather than retaining exact birth dates where unnecessary. |
| `baseline_mobility_status` | `VARCHAR(32)` | `NOT NULL` | `independent`, `assisted_aid`, `assisted_person`, `chair_bound` | Baseline functional mobility status at intake; must match one of the permitted categorical values. |

---

## 3. Table: `carer_observation_notes`

Stores structured and narrative observations captured during domiciliary care visits.

| Field Name | Data Type | Key / Constraint | Allowed Values / Format | Description & Data Quality Rules |
| :--- | :--- | :--- | :--- | :--- |
| `note_id` | `VARCHAR(20)` | `PRIMARY KEY`, `NOT NULL`, `UNIQUE` | e.g., `NOTE-000001` | Unique identifier for each observation record; must not be null or duplicated. |
| `patient_user_id` | `VARCHAR(15)` | `FOREIGN KEY -> patient_user.patient_user_id`, `NOT NULL` | Matches `patient_user.patient_user_id` | Links the observation to an existing `patient_user` record (referential integrity required). |
| `carer_id` | `VARCHAR(15)` | `NOT NULL` | e.g., `CARER-001` | Pseudonymised/coded identifier for the care worker recording the note; must not be null. |
| `visit_timestamp` | `TIMESTAMP` | `NOT NULL` | ISO-8601 (`YYYY-MM-DD HH:MM:SS`) | Date and time when the domiciliary visit occurred; must not be in the future relative to ingestion. |
| `ingestion_timestamp` | `TIMESTAMP` | `NOT NULL` | ISO-8601 (`YYYY-MM-DD HH:MM:SS`) | Date and time when the record entered the pipeline; must be `>= visit_timestamp` (flags late/backdated entries if anomalous). |
| `care_notes` | `VARCHAR(2000)` | `NULLABLE` | Free text | Free-text observational note from the care visit; isolated from mathematical risk scoring, trim whitespace, and avoid embedding direct identifiers in synthetic/analysed text. |
| `sit_to_stand_attempts` | `INTEGER` | `NULLABLE` | Integer `0`–`10` | Number of attempts required to transition from sitting to standing during observed transfer; out-of-range or negative values must fail validation/be quarantined. |
| `furniture_reliance_flag` | `BOOLEAN` | `NOT NULL` | `TRUE`, `FALSE` | Indicates whether the person relied on household furniture (e.g., tables, sofas, walls) for support/balance. |
| `walk_confidence_score` | `INTEGER` | `NULLABLE` | Integer `1`–`5` | Structured confidence indicator during walking (`1` = very low confidence/hesitant, `5` = high confidence); out-of-range values must be flagged/quarantined. |
| `behaviour_fear_change` | `VARCHAR(32)` | `NOT NULL` | `none`, `mild_increase`, `notable_increase`, `decrease`, `not_observed` | Observed change in fear or hesitancy around movement/transfers compared with prior visits. |

---

## 4. Table: `trajectory_score`

Stores longitudinal mobility risk/decline indicators computed from ordered observation history.

| Field Name | Data Type | Key / Constraint | Allowed Values / Format | Description & Data Quality Rules |
| :--- | :--- | :--- | :--- | :--- |
| `score_id` | `VARCHAR(20)` | `PRIMARY KEY`, `NOT NULL`, `UNIQUE` | e.g., `SCR-000001` | Unique identifier for each calculated trajectory score record. |
| `patient_user_id` | `VARCHAR(15)` | `FOREIGN KEY -> patient_user.patient_user_id`, `NOT NULL` | Matches `patient_user.patient_user_id` | Links the calculated score to an existing `patient_user` record. |
| `calculated_timestamp` | `TIMESTAMP` | `NOT NULL` | ISO-8601 (`YYYY-MM-DD HH:MM:SS`) | Timestamp when the trajectory score was computed; must align with point-in-time ordering to prevent data leakage. |
| `decline_score` | `INTEGER` | `NOT NULL` | Integer `0`–`10` | Composite longitudinal mobility decline/risk index derived from deterministic rule-based feature aggregation; must be strictly within `[0, 10]`. |
| `functional_risk_status` | `ENUM` / `VARCHAR(20)` | `NOT NULL` | `Green` (`0`–`3`), `Amber` (`4`–`7`), `Red` (`8`–`10`) | Categorical review tier mapped from `decline_score` to support timely community and physiotherapeutic review. |

---

## 5. Reference SNOMED-CT Concept Mapping (Illustrative)

Use these reference concepts for semantic standardisation and documentation clarity (verify active release editions when integrating formal terminology services):

| Clinical / Operational Concept | SNOMED-CT Concept ID | Preferred Term (SNOMED-CT) | Mapped Pipeline Field / Context |
| :--- | :--- | :--- | :--- |
| Reduced mobility | `8510008` | Reduced mobility (finding) | `baseline_mobility_status` / `decline_score` context |
| Difficulty transferring | `282771004` | Difficulty transferring (finding) | `sit_to_stand_attempts` / `furniture_reliance_flag` |
| Fear of falling | `225059002` | Fear of falling (finding) | `behaviour_fear_change` / `walk_confidence_score` |
| Domiciliary care visit | `430193006` | Domiciliary care (regime/therapy) | `carer_observation_notes` (`visit_timestamp`) |
