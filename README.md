# Domiciliary Mobility & Functional Risk Pipeline

## Clinical & Operational Context
Early detection of mobility decline and reduced mobility in community-dwelling older adults receiving domiciliary care is essential to support independence, identify emerging falls risk early, and reduce avoidable hospital admissions. This repository outlines a structured data engineering pipeline using 100% synthetic data to model longitudinal mobility observations, enforce data quality checks, and flag clinical review alerts without conflating distinct information sources.

## Clinical Domain Rationale
In domiciliary care, early recognition of mobility decline and functional preservation depends on structured longitudinal records rather than isolated or fragmented notes. Under-reporting of concerns about falling in older adults can be influenced by social stigma and reluctance to disclose vulnerability to professionals, even when experiences are shared with peers, while qualitative findings also distinguish between situational fear of falling and anticipatory fall-related anxiety (Nyman, McKeague and Satchell, 2026). Consistent with the *World Guidelines for Falls Prevention and Management* (Montero-Odasso et al., 2022) and non-clinical scope boundaries (Skills for Care and Skills for Health, 2013; Care Quality Commission, 2022), this design extends the `patient_user`, `carer's_observation_notes`, and `trajectory_score` structure to keep `patient_self_report`, `carer_or_family_observation` (including informal remarks relayed by family members during a visit), and `clinician_functional_assessment` separate so discrepancies trigger sensitive clinical review without overwriting the patient's own report or feeding free-text `care_notes` into automated scoring.

## Methodological & Ethical Limitations
- **Synthetic data only:** All records are synthetically generated (`Faker` and `pandas`) for demonstration purposes; no real patient, no real carer, or no real service-user data is used.
- **Triangulation scope:** Nyman, McKeague and Satchell (2026) conducted a qualitative study with older adults (n=22, mean age 75.1 years across six focus groups) and did not interview family members or carers directly or produce a quantitative dataset. Informal family accounts relayed to carers, carer/family observations, and behavioural indicators such as `furniture_reliance_flag` act strictly as operational triangulation signals for clinical review rather than direct equivalents of subjective patient experience or clinical diagnoses. Any real-world deployment would require formal clinical safety governance, validation, and Caldicott review.
- **Governance:** Aligned with UK GDPR, the Data Protection Act 2018, and Caldicott Principles.

## Planned Stack & Workflow
- **Language & Libraries:** Python (`pandas`, `Faker`)
- **Database / Storage:** SQLite (local prototype) and PostgreSQL (target relational model), with SNOMED-CT concept mapping