import os
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException

from app.database import init_db
from app.repositories import programmes
from app.schemas.programmes import ProgrammeCreate
from app.schemas.scanning import ScanJobCreate
from app.services import scanning


class ScanningTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "scan.db"
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(self.database_path)
        init_db(self.database_path)
        self.programme = programmes.create_programme(ProgrammeCreate(name="Scan Programme", platform="HackerOne", allowed_assets=["app.example.test"], excluded_assets=["admin.example.test"]))

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def test_scan_requires_approval_and_accepts_url_for_host_scope(self) -> None:
        job = scanning.create_job(ScanJobCreate(programme_id=self.programme.id, asset="https://app.example.test", notes="Manual test"))
        self.assertEqual(job.status, "planned")
        with self.assertRaises(HTTPException) as error:
            scanning.run_job(job.id)
        self.assertEqual(error.exception.status_code, 409)
        approved = scanning.approve_job(job.id)
        self.assertEqual(approved.status, "approved")

    def test_scan_rejects_excluded_asset(self) -> None:
        with self.assertRaises(HTTPException) as error:
            scanning.create_job(ScanJobCreate(programme_id=self.programme.id, asset="https://admin.example.test"))
        self.assertEqual(error.exception.status_code, 422)

    def test_scan_rejects_loopback_even_if_it_is_listed_in_scope(self) -> None:
        local_programme = programmes.create_programme(ProgrammeCreate(name="Local Programme", platform="Internal", allowed_assets=["127.0.0.1"]))
        with self.assertRaises(HTTPException) as error:
            scanning.create_job(ScanJobCreate(programme_id=local_programme.id, asset="http://127.0.0.1:8000"))
        self.assertEqual(error.exception.status_code, 422)


if __name__ == "__main__":
    unittest.main()
