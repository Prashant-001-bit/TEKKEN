import os
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException

from app.database import init_db
from app.repositories import programmes
from app.schemas.integrations import BurpCaptureCreate
from app.schemas.programmes import ProgrammeCreate
from app.services import integrations
from app.services import research
from app.schemas.research import ResearchSessionCreate


class IntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "integrations.db"
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(self.database_path)
        init_db(self.database_path)
        self.programme = programmes.create_programme(ProgrammeCreate(name="Burp Programme", platform="HackerOne", allowed_assets=["app.example.test"], excluded_assets=["admin.example.test"]))

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def _capture(self, asset="app.example.test"):
        return BurpCaptureCreate(
            programme_id=self.programme.id, asset=asset, method="GET", url="https://app.example.test/account", status_code=200,
            request="GET /account HTTP/1.1\nHost: app.example.test\nCookie: session=secret",
            response="HTTP/1.1 200 OK\nSet-Cookie: session=secret\n\naccount data",
        )

    def test_burp_capture_is_scope_checked_and_redacted(self) -> None:
        capture = integrations.import_burp_capture(self._capture())
        self.assertEqual(capture.review_status, "unreviewed")
        self.assertIn("Cookie: [REDACTED]", capture.request)
        self.assertIn("Set-Cookie: [REDACTED]", capture.response)

    def test_burp_capture_outside_scope_is_rejected(self) -> None:
        with self.assertRaises(HTTPException) as error:
            integrations.import_burp_capture(self._capture("outside.invalid"))
        self.assertEqual(error.exception.status_code, 422)

    def test_burp_capture_can_link_to_a_matching_research_session(self) -> None:
        session = research.create_session(ResearchSessionCreate(
            programme_id=self.programme.id,
            name="Capture review",
            objective="Review passive evidence from the account surface.",
            asset="app.example.test",
        ))
        payload = self._capture()
        payload.session_id = session.id
        capture = integrations.import_burp_capture(payload)
        self.assertEqual(capture.session_id, session.id)

    def test_burp_capture_rejects_session_from_another_programme(self) -> None:
        other = programmes.create_programme(ProgrammeCreate(name="Other Programme", platform="HackerOne", allowed_assets=["other.example.test"]))
        session = research.create_session(ResearchSessionCreate(
            programme_id=other.id,
            name="Other review",
            objective="Review passive evidence from the other surface.",
            asset="other.example.test",
        ))
        payload = self._capture()
        payload.session_id = session.id
        with self.assertRaises(HTTPException) as error:
            integrations.import_burp_capture(payload)
        self.assertEqual(error.exception.status_code, 422)


if __name__ == "__main__":
    unittest.main()
