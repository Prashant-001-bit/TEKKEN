import os
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException

from app.database import init_db
from app.repositories import programmes
from app.schemas.programmes import ProgrammeCreate
from app.schemas.toolbox import ToolRunRequest
from app.services import toolbox


class ToolboxTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "toolbox.db"
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(self.database_path)
        init_db(self.database_path)
        self.programme = programmes.create_programme(
            ProgrammeCreate(
                name="Toolbox Programme",
                platform="HackerOne",
                allowed_assets=["app.example.test"],
            )
        )

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def test_catalogue_contains_safe_and_manual_tools(self) -> None:
        tools = {item.id: item for item in toolbox.list_tools()}
        self.assertIn("baseline_http", tools)
        self.assertIn("httpx", tools)
        self.assertIn("nuclei", tools)
        self.assertEqual(tools["nuclei"].status, "manual_only")

    def test_command_preview_is_fixed_and_scope_checked(self) -> None:
        command = toolbox.preview_command("httpx", self.programme.id, "https://app.example.test")
        self.assertIn("httpx", command.command)
        self.assertIn("-json", command.command)
        self.assertIn("scope", command.safety_note.casefold())

    def test_preview_rejects_out_of_scope_asset(self) -> None:
        with self.assertRaises(HTTPException):
            toolbox.preview_command("httpx", self.programme.id, "outside.invalid")

    def test_high_risk_tool_cannot_execute_from_the_toolbox(self) -> None:
        with self.assertRaises(HTTPException) as context:
            toolbox.run_tool(
                ToolRunRequest(
                    tool_id="nuclei",
                    programme_id=self.programme.id,
                    asset="app.example.test",
                    human_approved=True,
                )
            )
        self.assertEqual(context.exception.status_code, 409)


if __name__ == "__main__":
    unittest.main()
