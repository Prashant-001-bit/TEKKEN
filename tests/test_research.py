import os
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException

from app.database import init_db
from app.repositories import programmes
from app.schemas.programmes import ProgrammeCreate
from app.schemas.research import ResearchSessionCreate, ResearchSessionUpdate, ResearchTaskUpdate
from app.services import research


class ResearchSessionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "research.db"
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(self.database_path)
        init_db(self.database_path)
        self.programme = programmes.create_programme(
            ProgrammeCreate(
                name="Research Programme",
                platform="HackerOne",
                allowed_assets=["app.example.test", "*.api.example.test"],
                excluded_assets=["admin.example.test"],
            )
        )

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def test_session_creates_safe_default_workflow(self) -> None:
        session = research.create_session(
            ResearchSessionCreate(
                programme_id=self.programme.id,
                name="API review",
                objective="Review imported API traffic for evidence-backed hypotheses.",
                asset="app.example.test",
            )
        )
        self.assertEqual(session.status, "planned")
        tasks = research.list_tasks(session.id)
        self.assertEqual(len(tasks), 6)
        self.assertEqual(tasks[0].kind, "scope_review")

        updated_session = research.update_session(session.id, ResearchSessionUpdate(status="active"))
        self.assertEqual(updated_session.status, "active")
        updated_task = research.update_task(tasks[0].id, ResearchTaskUpdate(status="done"))
        self.assertEqual(updated_task.status, "done")

    def test_session_rejects_out_of_scope_asset(self) -> None:
        with self.assertRaises(HTTPException) as error:
            research.create_session(
                ResearchSessionCreate(
                    programme_id=self.programme.id,
                    name="Unsafe session",
                    objective="This must never be attached to an outside target.",
                    asset="admin.example.test",
                )
            )
        self.assertEqual(error.exception.status_code, 422)


if __name__ == "__main__":
    unittest.main()
