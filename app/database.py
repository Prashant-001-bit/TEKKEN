"""SQLite connection and schema management."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.config import get_database_path


@contextmanager
def get_connection(database_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a configured connection and commit or roll back the transaction."""

    path = database_path or get_database_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _add_column_if_missing(
    connection: sqlite3.Connection,
    table_name: str,
    column_name: str,
    definition: str,
) -> None:
    columns = {
        row[1]
        for row in connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    }
    if column_name not in columns:
        connection.execute(
            f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}"
        )


def init_db(database_path: Path | None = None) -> None:
    """Create the MVP schema and apply small, non-destructive upgrades."""

    with get_connection(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS programmes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                platform TEXT NOT NULL,
                allowed_assets TEXT NOT NULL,
                excluded_assets TEXT NOT NULL,
                automation_rules TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT NOT NULL DEFAULT 'active',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        # Existing installations predate status and updated_at. These upgrades
        # preserve all existing rows and make the schema forward-compatible.
        _add_column_if_missing(
            connection, "programmes", "status", "TEXT NOT NULL DEFAULT 'active'"
        )
        _add_column_if_missing(
            connection, "programmes", "updated_at", "TIMESTAMP"
        )
        connection.execute(
            """
            UPDATE programmes
            SET updated_at = COALESCE(updated_at, created_at, CURRENT_TIMESTAMP),
                status = COALESCE(NULLIF(status, ''), 'active')
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS recon_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                programme_id INTEGER NOT NULL,
                asset TEXT NOT NULL,
                result_type TEXT NOT NULL,
                value TEXT NOT NULL,
                source TEXT NOT NULL,
                source_url TEXT DEFAULT '',
                collected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                review_status TEXT NOT NULL DEFAULT 'new',
                confidence TEXT NOT NULL DEFAULT 'medium',
                notes TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (programme_id) REFERENCES programmes(id) ON DELETE RESTRICT
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_recon_results_programme ON recon_results(programme_id)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_recon_results_status ON recon_results(review_status)"
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS findings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                programme_id INTEGER NOT NULL,
                recon_result_id INTEGER,
                title TEXT NOT NULL,
                asset TEXT NOT NULL,
                vulnerability_type TEXT NOT NULL,
                description TEXT NOT NULL,
                impact TEXT NOT NULL,
                remediation TEXT DEFAULT '',
                severity TEXT NOT NULL DEFAULT 'medium',
                confidence TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'draft',
                evidence TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (programme_id) REFERENCES programmes(id) ON DELETE RESTRICT,
                FOREIGN KEY (recon_result_id) REFERENCES recon_results(id) ON DELETE SET NULL
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_findings_programme ON findings(programme_id)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_findings_status ON findings(status)"
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS evidence (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                finding_id INTEGER NOT NULL,
                kind TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                source TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'unreviewed',
                validator_notes TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (finding_id) REFERENCES findings(id) ON DELETE CASCADE
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_evidence_finding ON evidence(finding_id)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_evidence_status ON evidence(status)"
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS severity_assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                finding_id INTEGER NOT NULL,
                impact TEXT NOT NULL,
                exploitability TEXT NOT NULL,
                scope_breadth TEXT NOT NULL,
                user_interaction TEXT NOT NULL,
                notes TEXT DEFAULT '',
                suggested_severity TEXT NOT NULL,
                rationale TEXT NOT NULL,
                decision TEXT NOT NULL DEFAULT 'pending',
                human_severity TEXT,
                reviewer_notes TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (finding_id) REFERENCES findings(id) ON DELETE CASCADE
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_severity_assessments_finding ON severity_assessments(finding_id)"
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                resource TEXT NOT NULL,
                resource_id INTEGER,
                method TEXT NOT NULL,
                path TEXT NOT NULL,
                status_code INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_audit_events_created ON audit_events(created_at)")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS automation_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                programme_id INTEGER NOT NULL,
                asset TEXT NOT NULL,
                task TEXT NOT NULL,
                schedule TEXT NOT NULL,
                notes TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'planned',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (programme_id) REFERENCES programmes(id) ON DELETE RESTRICT
            )
            """
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_automation_plans_programme ON automation_plans(programme_id)")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS burp_captures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                programme_id INTEGER NOT NULL,
                session_id INTEGER,
                asset TEXT NOT NULL,
                method TEXT NOT NULL,
                url TEXT NOT NULL,
                status_code INTEGER NOT NULL,
                request TEXT NOT NULL,
                response TEXT NOT NULL,
                notes TEXT DEFAULT '',
                review_status TEXT NOT NULL DEFAULT 'unreviewed',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (programme_id) REFERENCES programmes(id) ON DELETE RESTRICT
            )
            """
        )
        _add_column_if_missing(connection, "burp_captures", "session_id", "INTEGER")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_burp_captures_programme ON burp_captures(programme_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_burp_captures_session ON burp_captures(session_id)")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS analysis_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                programme_id INTEGER NOT NULL,
                capture_id INTEGER,
                candidates_created INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'completed',
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (programme_id) REFERENCES programmes(id) ON DELETE RESTRICT,
                FOREIGN KEY (capture_id) REFERENCES burp_captures(id) ON DELETE SET NULL
            )
            """
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_analysis_runs_programme ON analysis_runs(programme_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_analysis_runs_created ON analysis_runs(created_at)")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS scan_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                programme_id INTEGER NOT NULL,
                asset TEXT NOT NULL,
                notes TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'planned',
                result TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (programme_id) REFERENCES programmes(id) ON DELETE RESTRICT
            )
            """
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_scan_jobs_programme ON scan_jobs(programme_id)")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tool_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tool_id TEXT NOT NULL,
                programme_id INTEGER NOT NULL,
                asset TEXT NOT NULL,
                command TEXT NOT NULL,
                status TEXT NOT NULL,
                output TEXT NOT NULL DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (programme_id) REFERENCES programmes(id) ON DELETE RESTRICT
            )
            """
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_tool_runs_programme ON tool_runs(programme_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_tool_runs_created ON tool_runs(created_at)")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS research_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                programme_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                objective TEXT NOT NULL,
                asset TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'planned',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (programme_id) REFERENCES programmes(id) ON DELETE RESTRICT
            )
            """
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_research_sessions_programme ON research_sessions(programme_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_research_sessions_status ON research_sessions(status)")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS research_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                kind TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'todo',
                notes TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES research_sessions(id) ON DELETE CASCADE
            )
            """
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_research_tasks_session ON research_tasks(session_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_research_tasks_status ON research_tasks(status)")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS assistant_conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                programme_id INTEGER,
                title TEXT NOT NULL DEFAULT 'Research chat',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (programme_id) REFERENCES programmes(id) ON DELETE SET NULL
            )
            """
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_assistant_conversations_programme ON assistant_conversations(programme_id)")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS assistant_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                sources TEXT NOT NULL DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id) REFERENCES assistant_conversations(id) ON DELETE CASCADE
            )
            """
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_assistant_messages_conversation ON assistant_messages(conversation_id)")
