import os
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException

from app.database import init_db
from app.schemas.scope_import import ScopeTextImport
from app.services.scope_import import import_scope_text, parse_scope_text


class ScopeImportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(Path(self.temp_dir.name) / "scope.db")
        init_db()

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def test_parse_scope_text_supports_sections_and_prefixes(self) -> None:
        allowed, excluded = parse_scope_text("""In scope\napp.example.test\n+ api.example.test\nOut of scope\nadmin.example.test\n- staging.example.test""")
        self.assertEqual(allowed, ["app.example.test", "api.example.test"])
        self.assertEqual(excluded, ["admin.example.test", "staging.example.test"])

    def test_import_scope_text_creates_programme_without_network_fetching(self) -> None:
        programme = import_scope_text(ScopeTextImport(name="Imported scope", platform="HackerOne", raw_scope="app.example.test\nexclude: admin.example.test"))
        self.assertEqual(programme.allowed_assets, ["app.example.test"])
        self.assertEqual(programme.excluded_assets, ["admin.example.test"])

    def test_scope_text_requires_allowed_asset(self) -> None:
        with self.assertRaises(HTTPException):
            parse_scope_text("excluded\nadmin.example.test")


if __name__ == "__main__":
    unittest.main()
