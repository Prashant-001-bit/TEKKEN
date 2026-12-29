import os
import tempfile
import unittest
from pathlib import Path

from app.database import init_db
from app.repositories import programmes
from app.schemas.research import ResearchSessionCreate
from app.repositories import assistant as assistant_repository
from app.schemas.assistant import AssistantQuestion, ConversationCreate
from app.schemas.programmes import ProgrammeCreate
from app.routers.assistant import ask_assistant
from app.services import research
from app.routers.transfer import export_programmes, import_programmes
from app.services.transfer import export_workspace, restore_workspace
from app.schemas.transfer import ProgrammeImport


class AssistantTransferTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "assistant.db"
        self.previous_database_path = os.environ.get("BUGBOUNTY_DB_PATH")
        os.environ["BUGBOUNTY_DB_PATH"] = str(self.database_path)
        init_db(self.database_path)

    def tearDown(self) -> None:
        if self.previous_database_path is None:
            os.environ.pop("BUGBOUNTY_DB_PATH", None)
        else:
            os.environ["BUGBOUNTY_DB_PATH"] = self.previous_database_path
        self.temp_dir.cleanup()

    def test_assistant_is_grounded(self) -> None:
        programme = programmes.create_programme(ProgrammeCreate(name="Assistant Programme", platform="HackerOne", allowed_assets=["app.example.test"]))
        answer = ask_assistant(AssistantQuestion(question="What is in scope?", programme_id=programme.id))
        self.assertTrue(answer.grounded)
        self.assertIn("app.example.test", answer.answer)
        self.assertEqual(answer.sources, [f"programme:{programme.id}"])

    def test_programme_export_and_import(self) -> None:
        imported = import_programmes(ProgrammeImport(programmes=[ProgrammeCreate(name="Imported Programme", platform="Bugcrowd", allowed_assets=["import.example.test"])]))
        self.assertEqual(len(imported.programmes), 1)
        exported = export_programmes()
        self.assertEqual(exported.programmes[0].name, "Imported Programme")

    def test_workspace_export_contains_a_complete_local_snapshot(self) -> None:
        programmes.create_programme(ProgrammeCreate(name="Workspace Programme", platform="HackerOne", allowed_assets=["app.example.test"]))
        exported = export_workspace()
        self.assertEqual(exported.version, "1")
        self.assertEqual(len(exported.programmes), 1)
        self.assertTrue(exported.exported_at)
        self.assertEqual(exported.conversation_messages, [])

    def test_workspace_restore_appends_records_with_new_ids(self) -> None:
        programmes.create_programme(ProgrammeCreate(name="Restore Programme", platform="HackerOne", allowed_assets=["restore.example.test"]))
        exported = export_workspace()
        restored = restore_workspace(exported)
        self.assertEqual(restored.programmes, 1)
        self.assertEqual(len(programmes.list_programmes()), 2)
        self.assertIn("new local IDs", restored.message)

    def test_assistant_reports_next_research_task(self) -> None:
        programme = programmes.create_programme(ProgrammeCreate(name="Workflow Programme", platform="HackerOne", allowed_assets=["app.example.test"]))
        session = research.create_session(ResearchSessionCreate(programme_id=programme.id, name="API review", objective="Review imported evidence for safe manual verification.", asset="app.example.test"))
        answer = ask_assistant(AssistantQuestion(question="What should I do next?", programme_id=programme.id))
        self.assertIn("scope and automation rules", answer.answer)
        self.assertIn(f"research-session:{session.id}", answer.sources)

    def test_assistant_persists_conversation_messages(self) -> None:
        programme = programmes.create_programme(ProgrammeCreate(name="Chat Programme", platform="HackerOne", allowed_assets=["app.example.test"]))
        conversation = assistant_repository.create_conversation(ConversationCreate(programme_id=programme.id, title="API review chat"))
        answer = ask_assistant(AssistantQuestion(question="What is in scope?", conversation_id=conversation.id))
        self.assertEqual(answer.conversation_id, conversation.id)
        messages = assistant_repository.list_messages(conversation.id)
        self.assertEqual([message.role for message in messages], ["user", "assistant"])
        self.assertIn("app.example.test", messages[1].content)

    def test_assistant_accepts_context_without_claiming_verification(self) -> None:
        answer = ask_assistant(AssistantQuestion(question="What should I check next?", context="https://app.example.test"))
        self.assertIn("not fetched or verified", answer.answer)
        self.assertIn("user-context", answer.sources)


if __name__ == "__main__":
    unittest.main()
