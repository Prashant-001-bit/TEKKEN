import os
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException

from app.database import init_db
from app.repositories import findings as finding_repository
from app.repositories import integrations as integration_repository
from app.repositories import programmes as programme_repository
from app.schemas.evidence import EvidenceCreate, EvidenceUpdate
from app.schemas.findings import FindingCreate
from app.schemas.integrations import BurpCaptureCreate
from app.schemas.programmes import ProgrammeCreate
from app.services import evidence as evidence_service
from app.services.analysis import analyze_capture


class EvidenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "evidence.db"
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(self.database_path)
        init_db(self.database_path)
        programme = programme_repository.create_programme(
            ProgrammeCreate(name="Evidence Programme", platform="HackerOne", allowed_assets=["app.example.test"])
        )
        self.finding = finding_repository.create_finding(FindingCreate(
            programme_id=programme.id,
            title="Observed security issue in endpoint",
            asset="app.example.test",
            vulnerability_type="Information disclosure",
            description="The endpoint returns information that should not be exposed to an unauthorised user.",
            impact="An attacker could use the exposed information to improve further attacks.",
            evidence="The response was captured during a manual authorised review.",
        ))

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def test_evidence_starts_unreviewed_and_can_be_validated(self) -> None:
        evidence = evidence_service.create_evidence(EvidenceCreate(
            finding_id=self.finding.id,
            kind="response",
            title="Captured response",
            content="HTTP/1.1 200 OK\nContent-Type: application/json\n{\"debug\":true}",
            source="Manual browser capture",
        ))
        self.assertEqual(evidence.status, "unreviewed")
        validated = evidence_service.update_evidence(
            evidence.id, EvidenceUpdate(status="validated", validator_notes="Reviewed against the captured response.")
        )
        self.assertEqual(validated.status, "validated")

    def test_missing_finding_is_rejected(self) -> None:
        with self.assertRaises(HTTPException) as error:
            evidence_service.create_evidence(EvidenceCreate(
                finding_id=9999,
                kind="note",
                title="Missing finding evidence",
                content="This evidence cannot be attached to a missing finding.",
                source="Manual review",
            ))
        self.assertEqual(error.exception.status_code, 404)

    def test_analysis_candidate_can_promote_capture_excerpt_to_unreviewed_evidence(self) -> None:
        capture = integration_repository.create_burp_capture(
            BurpCaptureCreate(
                programme_id=self.finding.programme_id,
                asset="app.example.test",
                method="GET",
                url="https://app.example.test/debug",
                status_code=500,
                request="GET /debug HTTP/1.1",
                response="HTTP/1.1 500 Internal Server Error\n\nTraceback: details",
            ),
            "GET /debug HTTP/1.1",
            "HTTP/1.1 500 Internal Server Error\n\nTraceback: details",
        )
        candidate = analyze_capture(capture.id).candidates[0]
        promoted = evidence_service.promote_candidate_evidence(candidate.id)
        self.assertEqual(promoted.status, "unreviewed")
        self.assertIn(f"Burp capture #{capture.id}", promoted.source)
        self.assertEqual(evidence_service.promote_candidate_evidence(candidate.id).id, promoted.id)


if __name__ == "__main__":
    unittest.main()
