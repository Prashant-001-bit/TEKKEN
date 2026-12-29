import os
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException

from app.database import init_db
from app.repositories import programmes as programme_repository
from app.schemas.programmes import ProgrammeCreate
from app.schemas.recon import ReconResultCreate, ReconResultUpdate
from app.services import recon as recon_service


class ReconResultTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "recon.db"
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(self.database_path)
        init_db(self.database_path)
        self.programme = programme_repository.create_programme(
            ProgrammeCreate(
                name="Recon Test Programme",
                platform="HackerOne",
                allowed_assets=["*.example.test"],
                excluded_assets=["admin.example.test"],
            )
        )

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def test_create_and_review_in_scope_result(self) -> None:
        result = recon_service.create_result(
            ReconResultCreate(
                programme_id=self.programme.id,
                asset="api.example.test",
                result_type="endpoint",
                value="https://api.example.test/v1/status",
                source="Manual review",
            )
        )

        self.assertEqual(result.review_status, "new")
        updated = recon_service.update_result(
            result.id, ReconResultUpdate(review_status="reviewed", confidence="high")
        )
        self.assertEqual(updated.review_status, "reviewed")
        self.assertEqual(updated.confidence, "high")

    def test_excluded_and_out_of_scope_assets_are_rejected(self) -> None:
        for asset in ("admin.example.test", "outside.invalid"):
            with self.subTest(asset=asset):
                with self.assertRaises(HTTPException) as context:
                    recon_service.create_result(
                        ReconResultCreate(
                            programme_id=self.programme.id,
                            asset=asset,
                            result_type="subdomain",
                            value=asset,
                            source="Manual review",
                        )
                    )
                self.assertEqual(context.exception.status_code, 422)

    def test_missing_programme_is_rejected(self) -> None:
        with self.assertRaises(HTTPException) as context:
            recon_service.create_result(
                ReconResultCreate(
                    programme_id=9999,
                    asset="app.example.test",
                    result_type="technology",
                    value="FastAPI",
                    source="Manual review",
                )
            )
        self.assertEqual(context.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
