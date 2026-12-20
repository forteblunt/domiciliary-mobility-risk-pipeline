from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from statistics import median
import random
from typing import List, Dict, Any


@dataclass
class PatientUser:
    patient_user_id: str
    date_of_birth: str
    baseline_mobility_status: str


@dataclass
class CarerObservationNote:
    note_id: str
    patient_user_id: str
    carer_id: str
    visit_timestamp: str
    ingestion_timestamp: str
    care_notes: str
    sit_to_stand_attempts: int | None
    furniture_reliance_flag: bool
    walk_confidence_score: int | None
    behaviour_fear_change: str


@dataclass
class TrajectoryScore:
    score_id: str
    patient_user_id: str
    calculated_timestamp: str
    decline_score: int
    functional_risk_status: str


ALLOWED_BASELINE_STATUS = {"independent", "assisted_aid", "assisted_person", "chair_bound"}
ALLOWED_FEAR_CHANGES = {"none", "mild_increase", "notable_increase", "decrease", "not_observed"}
MAX_CONSECUTIVE_IMPUTATION = 2


def generate_synthetic_data(seed: int = 42) -> tuple[List[PatientUser], List[CarerObservationNote]]:
    """Generate 100% synthetic domiciliary care records aligned with DATA_DICTIONARY.md (0-10 scale)."""
    rng = random.Random(seed)

    patients = [
        PatientUser("PU-000001", "1942-05-14", "independent"),
        PatientUser("PU-000002", "1939-11-02", "assisted_aid"),
        PatientUser("PU-000003", "1946-08-23", "independent"),
    ]

    notes: List[CarerObservationNote] = []
    base_date = datetime(2026, 11, 1, 9, 0, 0)
    note_counter = 1

    for idx, patient in enumerate(patients):
        carer_id = f"CARER-00{idx + 1}"
        for visit_num in range(5):
            visit_dt = base_date + timedelta(days=visit_num * 5 + idx)
            ingestion_dt = visit_dt + timedelta(
                hours=rng.randint(0, 3), minutes=rng.randint(0, 45)
            )

            if patient.patient_user_id == "PU-000002":
                # Gradual functional and confidence deterioration across visits
                attempts = min(10, 2 + visit_num * 2)
                confidence = max(1, 5 - visit_num)
                furniture = visit_num >= 2
                fear = (
                    "notable_increase"
                    if visit_num >= 3
                    else ("mild_increase" if visit_num == 2 else "none")
                )
            else:
                attempts = rng.choice([1, 2])
                confidence = rng.choice([4, 5])
                furniture = False
                fear = rng.choice(["none", "not_observed"])

            note = CarerObservationNote(
                note_id=f"NOTE-{note_counter:06d}",
                patient_user_id=patient.patient_user_id,
                carer_id=carer_id,
                visit_timestamp=visit_dt.strftime("%Y-%m-%d %H:%M:%S"),
                ingestion_timestamp=ingestion_dt.strftime("%Y-%m-%d %H:%M:%S"),
                care_notes=f"Synthetic visit {visit_num + 1} observation for {patient.patient_user_id}.",
                sit_to_stand_attempts=attempts,
                furniture_reliance_flag=furniture,
                walk_confidence_score=confidence,
                behaviour_fear_change=fear,
            )
            notes.append(note)
            note_counter += 1

    # Deliberately anomalous record to test data quality quarantine (walk_confidence_score = 9)
    notes.append(
        CarerObservationNote(
            note_id=f"NOTE-{note_counter:06d}",
            patient_user_id="PU-000003",
            carer_id="CARER-003",
            visit_timestamp="2026-11-20 10:00:00",
            ingestion_timestamp="2026-11-20 10:30:00",
            care_notes="Synthetic anomaly test record: out-of-range confidence score.",
            sit_to_stand_attempts=2,
            furniture_reliance_flag=False,
            walk_confidence_score=9,
            behaviour_fear_change="none",
        )
    )

    return patients, notes


def validate_observations(
    patients: List[PatientUser], notes: List[CarerObservationNote]
) -> tuple[List[CarerObservationNote], List[Dict[str, Any]]]:
    """
    Validate referential integrity and domain constraints defined in DATA_DICTIONARY.md.
    Returns (valid_records, quarantined_records).
    """
    valid_patient_ids = {
        p.patient_user_id
        for p in patients
        if p.baseline_mobility_status in ALLOWED_BASELINE_STATUS
    }

    seen_note_ids: set[str] = set()
    valid_notes: List[CarerObservationNote] = []
    quarantine_log: List[Dict[str, Any]] = []

    for note in notes:
        errors: List[str] = []

        if not note.note_id or note.note_id in seen_note_ids:
            errors.append("null or duplicate note_id")
        seen_note_ids.add(note.note_id)

        if note.patient_user_id not in valid_patient_ids:
            errors.append(f"referential integrity failure: {note.patient_user_id}")

        if not note.carer_id:
            errors.append("missing carer_id")

        try:
            visit_dt = datetime.strptime(note.visit_timestamp, "%Y-%m-%d %H:%M:%S")
            ingestion_dt = datetime.strptime(note.ingestion_timestamp, "%Y-%m-%d %H:%M:%S")
            if ingestion_dt < visit_dt:
                errors.append("ingestion_timestamp precedes visit_timestamp")
        except ValueError:
            errors.append("invalid timestamp format (expected YYYY-MM-DD HH:MM:SS)")

        if note.sit_to_stand_attempts is not None and not (0 <= note.sit_to_stand_attempts <= 10):
            errors.append(f"sit_to_stand_attempts out of bounds [0-10]: {note.sit_to_stand_attempts}")

        if note.walk_confidence_score is not None and not (1 <= note.walk_confidence_score <= 5):
            errors.append(f"walk_confidence_score out of bounds [1-5]: {note.walk_confidence_score}")

        if note.behaviour_fear_change not in ALLOWED_FEAR_CHANGES:
            errors.append(f"invalid behaviour_fear_change value: {note.behaviour_fear_change}")

        if errors:
            quarantine_log.append(
                {
                    "note_id": note.note_id,
                    "patient_user_id": note.patient_user_id,
                    "reasons": errors,
                }
            )
        else:
            valid_notes.append(note)

    return valid_notes, quarantine_log


def classify_risk_status(score: int) -> str:
    """Map quantitative trajectory score (0-10) to Green (0-3), Amber (4-7), or Red (8-10)."""
    if score <= 3:
        return "Green"
    if score <= 7:
        return "Amber"
    return "Red"


def compute_trajectory_scores(
    patients: List[PatientUser], valid_notes: List[CarerObservationNote]
) -> tuple[List[TrajectoryScore], List[str]]:
    """
    Compute longitudinal trajectory scores (0-10) per service user from chronologically ordered
    valid observations (excluding free-text care_notes from mathematical calculation).
    Applies patient-specific rolling median imputation capped at two consecutive visits.
    """
    scores: List[TrajectoryScore] = []
    review_flags: List[str] = []
    score_counter = 1

    notes_by_patient: Dict[str, List[CarerObservationNote]] = {
        p.patient_user_id: [] for p in patients
    }
    for note in valid_notes:
        notes_by_patient[note.patient_user_id].append(note)

    for patient in patients:
        patient_notes = sorted(
            notes_by_patient[patient.patient_user_id],
            key=lambda n: (n.visit_timestamp, n.note_id),
        )

        if len(patient_notes) < 2:
            review_flags.append(
                f"{patient.patient_user_id}: insufficient longitudinal history (< 2 valid visits)"
            )
            continue

        # Patient-specific rolling median imputation (capped at 2 consecutive missing observations)
        history_attempts: List[int] = []
        history_confidence: List[int] = []
        missing_streak = 0
        needs_review = False

        for n in patient_notes:
            missing_here = n.sit_to_stand_attempts is None or n.walk_confidence_score is None
            if missing_here:
                missing_streak += 1
                if missing_streak > MAX_CONSECUTIVE_IMPUTATION:
                    needs_review = True
            else:
                missing_streak = 0

            if n.sit_to_stand_attempts is not None:
                imp_attempts = n.sit_to_stand_attempts
            elif history_attempts:
                imp_attempts = int(round(median(history_attempts)))
            else:
                imp_attempts = 2
                needs_review = True

            if n.walk_confidence_score is not None:
                imp_confidence = n.walk_confidence_score
            elif history_confidence:
                imp_confidence = int(round(median(history_confidence)))
            else:
                imp_confidence = 3
                needs_review = True

            history_attempts.append(imp_attempts)
            history_confidence.append(imp_confidence)

        if needs_review:
            review_flags.append(
                f"{patient.patient_user_id}: mandatory administrative/clinical review triggered due to missing data threshold"
            )

        # Evaluate the two most recent valid visits to capture current trajectory
        recent = patient_notes[-2:]
        recent_attempts = history_attempts[-2:]
        recent_confidence = history_confidence[-2:]

        avg_attempts = sum(recent_attempts) / len(recent_attempts)
        avg_confidence = sum(recent_confidence) / len(recent_confidence)
        furniture_count = sum(1 for r in recent if r.furniture_reliance_flag)

        # Normalised rule-based components summing to a 0-10 scale
        attempts_component = min(3.0, (avg_attempts / 10.0) * 3.0)            # up to 3 pts
        confidence_component = min(3.0, ((5.0 - avg_confidence) / 4.0) * 3.0)  # up to 3 pts
        furniture_component = furniture_count * 1.0                          # up to 2 pts

        fear_weights = {
            "none": 0.0,
            "not_observed": 0.0,
            "decrease": 0.0,
            "mild_increase": 1.0,
            "notable_increase": 2.0,
        }
        fear_component = max(fear_weights.get(r.behaviour_fear_change, 0.0) for r in recent)  # up to 2 pts

        raw_score = attempts_component + confidence_component + furniture_component + fear_component
        decline_score = max(0, min(10, int(round(raw_score))))
        risk_status = classify_risk_status(decline_score)

        latest_note = patient_notes[-1]
        scores.append(
            TrajectoryScore(
                score_id=f"SCR-{score_counter:06d}",
                patient_user_id=patient.patient_user_id,
                calculated_timestamp=latest_note.ingestion_timestamp,
                decline_score=decline_score,
                functional_risk_status=risk_status,
            )
        )
        score_counter += 1

    return scores, review_flags


if __name__ == "__main__":
    users, obs_notes = generate_synthetic_data()
    valid_obs, quarantined_obs = validate_observations(users, obs_notes)
    trajectory_results, flags = compute_trajectory_scores(users, valid_obs)

    print(f"Synthetic service users generated: {len(users)}")
    print(f"Validated observations: {len(valid_obs)} | Quarantined: {len(quarantined_obs)}")

    print("\nTrajectory score outputs (0-10 scale: Green 0-3, Amber 4-7, Red 8-10):")
    for item in trajectory_results:
        print(
            f" - {item.score_id} | {item.patient_user_id} | "
            f"decline_score: {item.decline_score}/10 | status: {item.functional_risk_status}"
        )

    if quarantined_obs:
        print("\nQuarantined records:")
        for q in quarantined_obs:
            print(f" - {q['note_id']} ({q['patient_user_id']}): {', '.join(q['reasons'])}")

    if flags:
        print("\nReview flags:")
        for flag in flags:
            print(f" - {flag}")
