import os
import tempfile
import unittest
from pathlib import Path

from app.database import init_db
from app.repositories import evidence as evidence_repository
from app.repositories import findings as finding_repository
from app.repositories import programmes as programme_repository
from app.schemas.evidence import EvidenceCreate
from app.schemas.findings import FindingCreate
from app.schemas.programmes import ProgrammeCreate
from app.services.reports import generate_finding_report, generate_programme_report
from app.routers.reports import programme_markdown


class ReportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "reports.db"
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(self.database_path)
        init_db(self.database_path)
        programme = programme_repository.create_programme(
            ProgrammeCreate(name="Report Programme", platform="HackerOne", allowed_assets=["app.example.test"])
        )
        self.finding = finding_repository.create_finding(FindingCreate(
            programme_id=programme.id,
            title="Reportable issue in endpoint",
            asset="app.example.test",
            vulnerability_type="Access control",
            description="The endpoint permits access to a protected resource without authorisation.",
            impact="Unauthorised users may read protected information.",
            evidence="The behaviour was observed during an authorised manual review.",
        ))

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def test_report_contains_recorded_content_and_validation_state(self) -> None:
        evidence_repository.create_evidence(EvidenceCreate(
            finding_id=self.finding.id,
            kind="response",
            title="Observed response",
            content="HTTP/1.1 200 OK\n{\"protected\":true}",
            source="Manual capture",
            status="validated",
        ))
        report = generate_finding_report(self.finding.id)
        self.assertEqual(report.validated_evidence_count, 1)
        self.assertIn("Reportable issue in endpoint", report.markdown)
        self.assertIn("Validation: validated", report.markdown)
        self.assertIn("Human validation is required", report.markdown)

    def test_programme_report_bundles_findings_and_scope(self) -> None:
        report = generate_programme_report(self.finding.programme_id)
        self.assertEqual(report.finding_count, 1)
        self.assertIn("Report Programme", report.markdown)
        self.assertIn("Reportable issue in endpoint", report.markdown)
        self.assertIn("working draft", report.markdown)

    def test_programme_markdown_endpoint_returns_downloadable_content(self) -> None:
        response = programme_markdown(self.finding.programme_id)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.media_type, "text/markdown")
        self.assertIn("Reportable issue in endpoint", response.body.decode())


if __name__ == "__main__":
    unittest.main()
