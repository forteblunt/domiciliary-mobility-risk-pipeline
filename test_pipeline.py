import copy
import unittest

from pipeline_mvp import (
    compute_trajectory_scores,
    generate_synthetic_data,
    validate_observations,
)


class TestDomiciliaryMobilityPipeline(unittest.TestCase):
    def setUp(self) -> None:
        self.users, self.observations = generate_synthetic_data()

    def test_synthetic_data_is_generated(self) -> None:
        self.assertGreater(len(self.users), 0)
        self.assertGreater(len(self.observations), 0)

    def test_quarantines_unknown_patient_reference(self) -> None:
        self.assertGreater(len(self.observations), 0)
        orphan_obs = copy.deepcopy(self.observations[0])
        if isinstance(orphan_obs, dict):
            orphan_obs["patient_user_id"] = "PU-999999"
        else:
            setattr(orphan_obs, "patient_user_id", "PU-999999")

        _, quarantined = validate_observations(self.users, [orphan_obs])
        self.assertEqual(len(quarantined), 1)

    def test_trajectory_scores_stay_within_zero_to_ten_bounds(self) -> None:
        valid_notes, _ = validate_observations(self.users, self.observations)
        scores, _ = compute_trajectory_scores(self.users, valid_notes)

        self.assertGreater(len(scores), 0)
        for item in scores:
            score = (
                item.get("decline_score")
                if isinstance(item, dict)
                else getattr(item, "decline_score", None)
            )
            status = (
                item.get("functional_risk_status")
                if isinstance(item, dict)
                else getattr(item, "functional_risk_status", None)
            )
            self.assertIsNotNone(score)
            self.assertGreaterEqual(score, 0)
            self.assertLessEqual(score, 10)
            self.assertIn(status, {"Green", "Amber", "Red"})


if __name__ == "__main__":
    unittest.main()

