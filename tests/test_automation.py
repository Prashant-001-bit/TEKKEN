import os
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException

from app.database import init_db
from app.repositories import programmes
from app.schemas.automation import AutomationPlanCreate
from app.schemas.programmes import ProgrammeCreate
from app.services import automation


class AutomationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "automation.db"
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(self.database_path)
        init_db(self.database_path)
        self.programme = programmes.create_programme(ProgrammeCreate(name="Automation Programme", platform="HackerOne", allowed_assets=["app.example.test"], excluded_assets=["admin.example.test"]))

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def test_plan_requires_scope_and_approval(self) -> None:
        plan = automation.create_plan(AutomationPlanCreate(programme_id=self.programme.id, asset="app.example.test", task="passive_inventory", schedule="manual approval"))
        self.assertEqual(plan.status, "planned")
        approved = automation.approve_plan(plan.id)
        self.assertEqual(approved.status, "approved")

    def test_out_of_scope_plan_is_rejected(self) -> None:
        with self.assertRaises(HTTPException) as error:
            automation.create_plan(AutomationPlanCreate(programme_id=self.programme.id, asset="outside.invalid", task="recon_import", schedule="manual"))
        self.assertEqual(error.exception.status_code, 422)


if __name__ == "__main__":
    unittest.main()
