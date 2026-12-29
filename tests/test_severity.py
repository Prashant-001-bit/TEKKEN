import os
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException

from app.database import init_db
from app.repositories import findings as finding_repository
from app.repositories import programmes as programme_repository
from app.schemas.findings import FindingCreate
from app.schemas.programmes import ProgrammeCreate
from app.schemas.severity import SeverityAssessmentCreate, SeverityAssessmentDecision
from app.services import severity as severity_service


class SeverityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "severity.db"
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(self.database_path)
        init_db(self.database_path)
        programme = programme_repository.create_programme(
            ProgrammeCreate(name="Severity Programme", platform="HackerOne", allowed_assets=["app.example.test"])
        )
        self.finding = finding_repository.create_finding(FindingCreate(
            programme_id=programme.id,
            title="High impact issue in application",
            asset="app.example.test",
            vulnerability_type="Access control",
            description="A user can access a resource that belongs to another account without authorisation.",
            impact="Sensitive account data could be exposed to an unauthorised user.",
            evidence="The access response was captured during an authorised manual review.",
        ))

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def test_suggestion_is_explainable_and_human_acceptance_updates_finding(self) -> None:
        assessment = severity_service.create_assessment(SeverityAssessmentCreate(
            finding_id=self.finding.id,
            impact="high",
            exploitability="high",
            scope_breadth="high",
            user_interaction="not_required",
        ))
        self.assertEqual(assessment.suggested_severity, "critical")
        self.assertIn("transparent score=10", assessment.rationale)
        decided = severity_service.decide_assessment(assessment.id, SeverityAssessmentDecision(decision="accepted"))
        self.assertEqual(decided.decision, "accepted")
        self.assertEqual(finding_repository.get_finding(self.finding.id).severity, "critical")

    def test_override_requires_explicit_severity(self) -> None:
        assessment = severity_service.create_assessment(SeverityAssessmentCreate(
            finding_id=self.finding.id,
            impact="high", exploitability="high", scope_breadth="medium", user_interaction="required",
        ))
        with self.assertRaises(HTTPException) as error:
            severity_service.decide_assessment(assessment.id, SeverityAssessmentDecision(decision="overridden"))
        self.assertEqual(error.exception.status_code, 422)


if __name__ == "__main__":
    unittest.main()
