import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from pydantic import ValidationError

from app.database import init_db
from app.repositories import programmes as programme_repository
from app.schemas.programmes import ProgrammeCreate, ProgrammeUpdate


class ProgrammeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test.db"
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(self.database_path)
        init_db(self.database_path)

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def test_create_and_read_normalizes_assets(self) -> None:
        payload = ProgrammeCreate(
            name=" Example Programme ",
            platform=" HackerOne ",
            allowed_assets=[" app.example.com ", "APP.EXAMPLE.COM", "api.example.com"],
            excluded_assets=["admin.example.com"],
        )

        programme = programme_repository.create_programme(payload)

        self.assertEqual(programme.name, "Example Programme")
        self.assertEqual(programme.allowed_assets, ["app.example.com", "api.example.com"])
        self.assertEqual(programme.status, "active")
        self.assertIsInstance(programme.created_at, str)
        self.assertIsInstance(programme.updated_at, str)

    def test_update_preserves_scope_rules(self) -> None:
        created = programme_repository.create_programme(
            ProgrammeCreate(
                name="Research Programme",
                platform="Bugcrowd",
                allowed_assets=["app.example.test"],
            )
        )

        update = ProgrammeUpdate(status="paused", notes="Awaiting manual review")
        merged = created.model_dump(include={
            "name", "platform", "allowed_assets", "excluded_assets",
            "automation_rules", "notes", "status"
        })
        merged.update(update.model_dump(exclude_unset=True))
        validated = ProgrammeCreate.model_validate(merged)
        updated = programme_repository.update_programme(
            created.id, validated.model_dump()
        )

        self.assertIsNotNone(updated)
        self.assertEqual(updated.status, "paused")
        self.assertEqual(updated.notes, "Awaiting manual review")

    def test_search_and_status_filter(self) -> None:
        programme_repository.create_programme(
            ProgrammeCreate(
                name="Alpha Research", platform="HackerOne", allowed_assets=["alpha.test"]
            )
        )
        paused = programme_repository.create_programme(
            ProgrammeCreate(
                name="Beta Research", platform="Bugcrowd", allowed_assets=["beta.test"], status="paused"
            )
        )

        self.assertEqual(len(programme_repository.list_programmes(search="Alpha")), 1)
        self.assertEqual(programme_repository.list_programmes(status="paused")[0].id, paused.id)

    def test_programme_listing_supports_limit_and_offset(self) -> None:
        for name in ("First Research", "Second Research", "Third Research"):
            programme_repository.create_programme(ProgrammeCreate(name=name, platform="HackerOne", allowed_assets=[name.casefold().replace(" ", "-") + ".test"]))
        first_page = programme_repository.list_programmes(limit=2, offset=0)
        second_page = programme_repository.list_programmes(limit=2, offset=2)
        self.assertEqual(len(first_page), 2)
        self.assertEqual(len(second_page), 1)
        self.assertNotEqual(first_page[0].id, second_page[0].id)

    def test_scope_overlap_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            ProgrammeCreate(
                name="Invalid Programme",
                platform="HackerOne",
                allowed_assets=["app.example.com"],
                excluded_assets=["APP.EXAMPLE.COM"],
            )

    def test_legacy_database_migrates_without_losing_data(self) -> None:
        legacy_path = Path(self.temp_dir.name) / "legacy.db"
        connection = sqlite3.connect(legacy_path)
        connection.execute(
            """
            CREATE TABLE programmes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                platform TEXT NOT NULL,
                allowed_assets TEXT NOT NULL,
                excluded_assets TEXT NOT NULL,
                automation_rules TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            INSERT INTO programmes
                (name, platform, allowed_assets, excluded_assets)
            VALUES (?, ?, ?, ?)
            """,
            ("Legacy", "HackerOne", json.dumps(["legacy.test"]), json.dumps([])),
        )
        connection.commit()
        connection.close()

        init_db(legacy_path)
        connection = sqlite3.connect(legacy_path)
        columns = {row[1] for row in connection.execute("PRAGMA table_info(programmes)")}
        row = connection.execute(
            "SELECT name, status, updated_at FROM programmes WHERE id = 1"
        ).fetchone()
        connection.close()

        self.assertIn("status", columns)
        self.assertIn("updated_at", columns)
        self.assertEqual(row[0], "Legacy")
        self.assertEqual(row[1], "active")
        self.assertIsNotNone(row[2])

        created = programme_repository.create_programme(
            ProgrammeCreate(name="After Migration", platform="HackerOne", allowed_assets=["new.test"])
        )
        self.assertIsInstance(created.updated_at, str)


if __name__ == "__main__":
    unittest.main()
