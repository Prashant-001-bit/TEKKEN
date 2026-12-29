import os
import tempfile
import unittest
from pathlib import Path

from app.database import init_db
from app.repositories import analysis, integrations, programmes
from app.schemas.integrations import BurpCaptureCreate
from app.schemas.programmes import ProgrammeCreate
from app.services.analysis import analyze_capture, analyze_programme_captures


class AnalysisTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "analysis.db"
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(self.database_path)
        init_db(self.database_path)
        self.programme = programmes.create_programme(ProgrammeCreate(name="Analysis Programme", platform="HackerOne", allowed_assets=["app.example.test"]))

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def test_capture_creates_draft_candidate_from_observed_signal(self) -> None:
        capture = integrations.create_burp_capture(
            BurpCaptureCreate(programme_id=self.programme.id, asset="app.example.test", method="GET", url="https://app.example.test/debug", status_code=500, request="GET /debug HTTP/1.1", response="HTTP/1.1 500 Internal Server Error\n\nTraceback: debug details"),
            "GET /debug HTTP/1.1", "HTTP/1.1 500 Internal Server Error\n\nTraceback: debug details",
        )
        result = analyze_capture(capture.id)
        self.assertEqual(len(result.candidates), 1)
        self.assertEqual(result.candidates[0].status, "draft")
        self.assertIn("manual verification", result.candidates[0].description)
        runs = analysis.list_runs(self.programme.id)
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0].capture_id, capture.id)

    def test_clean_capture_creates_no_finding(self) -> None:
        capture = integrations.create_burp_capture(
            BurpCaptureCreate(programme_id=self.programme.id, asset="app.example.test", method="GET", url="https://app.example.test/", status_code=200, request="GET / HTTP/1.1", response="HTTP/1.1 200 OK\n\nWelcome"),
            "GET / HTTP/1.1", "HTTP/1.1 200 OK\n\nWelcome",
        )
        self.assertEqual(analyze_capture(capture.id).candidates, [])

    def test_analysis_covers_cookie_and_directory_signals_without_duplicates(self) -> None:
        capture = integrations.create_burp_capture(
            BurpCaptureCreate(
                programme_id=self.programme.id,
                asset="app.example.test",
                method="GET",
                url="https://app.example.test/files",
                status_code=200,
                request="GET /files HTTP/1.1",
                response="HTTP/1.1 200 OK\nSet-Cookie: session=abc\n\n<title>Index of /</title>",
            ),
            "GET /files HTTP/1.1",
            "HTTP/1.1 200 OK\nSet-Cookie: session=abc\n\n<title>Index of /</title>",
        )
        first = analyze_capture(capture.id)
        self.assertEqual(len(first.candidates), 2)
        second = analyze_capture(capture.id)
        self.assertEqual(second.candidates, [])
        self.assertIn("not duplicated", second.message)

    def test_programme_batch_analysis_only_uses_stored_captures(self) -> None:
        integrations.create_burp_capture(
            BurpCaptureCreate(
                programme_id=self.programme.id,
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
        result = analyze_programme_captures(self.programme.id)
        self.assertEqual(result.captures_analyzed, 1)
        self.assertEqual(result.candidates_created, 1)
        repeated = analyze_programme_captures(self.programme.id)
        self.assertEqual(repeated.candidates_created, 0)
        runs = analysis.list_runs(self.programme.id)
        self.assertTrue(any(run.capture_id is None for run in runs))


if __name__ == "__main__":
    unittest.main()
