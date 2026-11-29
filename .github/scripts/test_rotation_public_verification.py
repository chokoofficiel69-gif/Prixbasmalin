import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "rotate-home-deals.yml"


class RotationPublicVerificationTests(unittest.TestCase):
    def test_public_snapshot_mismatch_is_retried(self):
        source = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("for attempt in $(seq 1 60)", source)
        self.assertIn("if node --input-type=module <<'NODE'; then", source)
        self.assertIn("Snapshot public pas encore conforme (tentative $attempt/60)", source)
        self.assertIn("sleep 5", source)

    def test_verification_keeps_the_image_and_snapshot_guards(self):
        source = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("verified.length !== 48 || unique !== 48", source)
        self.assertIn("g.image_provenance !== \"Flux marchand Awin autorisé\"", source)
        self.assertIn("rotation.last_rotated_at !== process.env.EXPECTED_ROTATED_AT", source)
        self.assertIn("data.awin_fetched_at !== process.env.EXPECTED_AWIN_FETCHED_AT", source)


if __name__ == "__main__":
    unittest.main()
