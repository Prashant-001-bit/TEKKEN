import os
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException

from app.database import init_db
from app.repositories import programmes as programme_repository
from app.repositories import recon as recon_repository
from app.schemas.findings import FindingCreate, FindingUpdate
from app.schemas.evidence import EvidenceCreate
from app.schemas.programmes import ProgrammeCreate
from app.schemas.recon import ReconResultCreate
from app.services import findings as finding_service
from app.services import evidence as evidence_service


class FindingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "findings.db"
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(self.database_path)
        init_db(self.database_path)
        self.programme = programme_repository.create_programme(
            ProgrammeCreate(name="Finding Programme", platform="HackerOne", allowed_assets=["app.example.test"])
        )

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def _payload(self, **overrides):
        values = dict(
            programme_id=self.programme.id,
            title="Reflected input in search endpoint",
            asset="app.example.test",
            vulnerability_type="Cross-site scripting",
            description="The search endpoint reflects attacker-controlled input into the response without safe encoding.",
            impact="A victim could execute attacker-controlled script in the application security context.",
            remediation="Encode untrusted output according to its rendering context.",
            severity="high",
            confidence="medium",
            evidence="Observed the payload reflected in the HTTP response during manual review.",
        )
        values.update(overrides)
        return FindingCreate(**values)

    def test_create_and_update_finding(self) -> None:
        finding = finding_service.create_finding(self._payload())
        self.assertEqual(finding.status, "draft")
        updated = finding_service.update_finding(finding.id, FindingUpdate(status="triage", confidence="high"))
        self.assertEqual(updated.status, "triage")
        self.assertEqual(updated.confidence, "high")

    def test_scope_and_evidence_ownership_are_enforced(self) -> None:
        with self.assertRaises(HTTPException) as scope_error:
            finding_service.create_finding(self._payload(asset="outside.invalid"))
        self.assertEqual(scope_error.exception.status_code, 422)

        other = programme_repository.create_programme(
            ProgrammeCreate(name="Other Programme", platform="Bugcrowd", allowed_assets=["other.example.test"])
        )
        recon = recon_repository.create_result(
            ReconResultCreate(programme_id=other.id, asset="other.example.test", result_type="endpoint", value="/admin", source="Manual")
        )
        with self.assertRaises(HTTPException) as evidence_error:
            finding_service.create_finding(self._payload(recon_result_id=recon.id))
        self.assertEqual(evidence_error.exception.status_code, 422)

    def test_missing_programme_is_rejected(self) -> None:
        with self.assertRaises(HTTPException) as error:
            finding_service.create_finding(self._payload(programme_id=9999))
        self.assertEqual(error.exception.status_code, 404)

    def test_acceptance_requires_human_validated_evidence(self) -> None:
        finding = finding_service.create_finding(self._payload())
        with self.assertRaises(HTTPException) as error:
            finding_service.update_finding(finding.id, FindingUpdate(status="accepted"))
        self.assertEqual(error.exception.status_code, 409)
        evidence_service.create_evidence(EvidenceCreate(
            finding_id=finding.id,
            kind="response",
            title="Validated response",
            content="HTTP/1.1 200 OK\n\nValidated observation",
            source="Human review",
            status="validated",
        ))
        accepted = finding_service.update_finding(finding.id, FindingUpdate(status="accepted"))
        self.assertEqual(accepted.status, "accepted")


if __name__ == "__main__":
    unittest.main()
