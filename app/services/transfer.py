"""Safe, read-only workspace backup generation."""

from datetime import datetime, timezone

from fastapi import HTTPException

from app.repositories import analysis, assistant, evidence, findings, integrations, programmes, recon, research
from app.schemas.assistant import ConversationCreate
from app.schemas.evidence import EvidenceCreate
from app.schemas.findings import FindingCreate, FindingUpdate
from app.schemas.integrations import BurpCaptureCreate
from app.schemas.programmes import ProgrammeCreate
from app.schemas.recon import ReconResultCreate
from app.schemas.research import ResearchSessionCreate, ResearchTaskCreate, ResearchTaskUpdate
from app.schemas.transfer import WorkspaceExport, WorkspaceRestoreResult
from app.services import integrations as integration_service
from app.services import findings as finding_service


def export_workspace() -> WorkspaceExport:
    sessions = research.list_sessions()
    conversations = assistant.list_conversations()
    return WorkspaceExport(
        exported_at=datetime.now(timezone.utc).isoformat(),
        programmes=programmes.list_programmes(),
        recon_results=recon.list_results(),
        findings=findings.list_findings(),
        evidence=evidence.list_evidence(),
        burp_captures=integrations.list_burp_captures(),
        research_sessions=sessions,
        research_tasks=[task for session in sessions for task in research.list_tasks(session.id)],
        analysis_runs=analysis.list_runs(),
        conversations=conversations,
        conversation_messages=[message for conversation in conversations for message in assistant.list_messages(conversation.id)],
    )


def _require_unique(values: list[int], label: str) -> None:
    if len(values) != len(set(values)):
        raise HTTPException(422, f"Workspace backup contains duplicate {label} IDs")


def _validate_workspace(payload: WorkspaceExport) -> None:
    if payload.version != "1":
        raise HTTPException(422, f"Unsupported workspace backup version: {payload.version}")
    programme_ids = [item.id for item in payload.programmes]
    session_ids = [item.id for item in payload.research_sessions]
    capture_ids = [item.id for item in payload.burp_captures]
    finding_ids = [item.id for item in payload.findings]
    recon_ids = [item.id for item in payload.recon_results]
    conversation_ids = [item.id for item in payload.conversations]
    for values, label in ((programme_ids, "programme"), (session_ids, "research session"), (capture_ids, "capture"), (finding_ids, "finding"), (recon_ids, "recon"), (conversation_ids, "conversation")):
        _require_unique(values, label)
    programmes_set = set(programme_ids)
    sessions = {item.id: item for item in payload.research_sessions}
    captures = {item.id: item for item in payload.burp_captures}
    findings_set = set(finding_ids)
    recon_set = set(recon_ids)
    conversations_set = set(conversation_ids)
    if any(item.programme_id not in programmes_set for item in payload.recon_results + payload.findings + payload.research_sessions + payload.burp_captures + payload.analysis_runs):
        raise HTTPException(422, "Workspace backup contains a record linked to a missing programme")
    if any(item.recon_result_id is not None and item.recon_result_id not in recon_set for item in payload.findings):
        raise HTTPException(422, "Workspace backup contains a finding linked to a missing recon result")
    if any(item.finding_id not in findings_set for item in payload.evidence):
        raise HTTPException(422, "Workspace backup contains evidence linked to a missing finding")
    if any(item.session_id not in sessions for item in payload.research_tasks):
        raise HTTPException(422, "Workspace backup contains a task linked to a missing session")
    if any(item.session_id is not None and item.session_id not in sessions for item in payload.burp_captures):
        raise HTTPException(422, "Workspace backup contains a capture linked to a missing session")
    if any(item.capture_id is not None and item.capture_id not in captures for item in payload.analysis_runs):
        raise HTTPException(422, "Workspace backup contains analysis history linked to a missing capture")
    if any(item.conversation_id not in conversations_set for item in payload.conversation_messages):
        raise HTTPException(422, "Workspace backup contains a message linked to a missing conversation")


def restore_workspace(payload: WorkspaceExport) -> WorkspaceRestoreResult:
    """Append a validated backup to the current database with remapped IDs."""

    _validate_workspace(payload)
    programme_map: dict[int, int] = {}
    for item in payload.programmes:
        created = programmes.create_programme(ProgrammeCreate.model_validate(item.model_dump(exclude={"id", "created_at", "updated_at"})))
        programme_map[item.id] = created.id

    recon_map: dict[int, int] = {}
    for item in payload.recon_results:
        values = item.model_dump(exclude={"id", "created_at", "updated_at"})
        values["programme_id"] = programme_map[item.programme_id]
        created = recon.create_result(ReconResultCreate.model_validate(values))
        recon_map[item.id] = created.id

    finding_map: dict[int, int] = {}
    pending_statuses: dict[int, str] = {}
    for item in payload.findings:
        values = item.model_dump(exclude={"id", "created_at", "updated_at"})
        values["programme_id"] = programme_map[item.programme_id]
        values["recon_result_id"] = recon_map.get(item.recon_result_id)
        original_status = values["status"]
        if original_status in {"accepted", "resolved"}:
            values["status"] = "draft"
        created = findings.create_finding(FindingCreate.model_validate(values))
        finding_map[item.id] = created.id
        if original_status in {"accepted", "resolved"}:
            pending_statuses[created.id] = original_status

    evidence_count = 0
    for item in payload.evidence:
        values = item.model_dump(exclude={"id", "created_at", "updated_at"})
        values["finding_id"] = finding_map[item.finding_id]
        evidence.create_evidence(EvidenceCreate.model_validate(values))
        evidence_count += 1
    for finding_id, original_status in pending_statuses.items():
        finding_service.update_finding(finding_id, FindingUpdate(status=original_status))

    session_map: dict[int, int] = {}
    for item in payload.research_sessions:
        values = item.model_dump(include={"programme_id", "name", "objective", "asset", "notes"})
        values["programme_id"] = programme_map[item.programme_id]
        created = research.create_session(ResearchSessionCreate.model_validate(values))
        session_map[item.id] = created.id

    task_count = 0
    for item in payload.research_tasks:
        values = item.model_dump(include={"title", "kind", "priority", "notes", "status"})
        status = values.pop("status", "todo")
        created = research.create_task(session_map[item.session_id], ResearchTaskCreate.model_validate(values))
        if status != "todo":
            research.update_task(created.id, ResearchTaskUpdate(status=status))
        task_count += 1

    capture_map: dict[int, int] = {}
    for item in payload.burp_captures:
        values = item.model_dump(exclude={"id", "review_status", "created_at", "updated_at"})
        values["programme_id"] = programme_map[item.programme_id]
        values["session_id"] = session_map.get(item.session_id)
        created = integration_service.import_burp_capture(BurpCaptureCreate.model_validate(values))
        capture_map[item.id] = created.id

    analysis_count = 0
    for item in payload.analysis_runs:
        analysis.create_run(programme_id=programme_map[item.programme_id], capture_id=capture_map.get(item.capture_id), candidates_created=item.candidates_created, status=item.status, message=item.message)
        analysis_count += 1

    conversation_map: dict[int, int] = {}
    for item in payload.conversations:
        created = assistant.create_conversation(ConversationCreate(programme_id=programme_map.get(item.programme_id), title=item.title))
        conversation_map[item.id] = created.id
    message_count = 0
    for item in payload.conversation_messages:
        assistant.add_message(conversation_map[item.conversation_id], item.role, item.content, item.sources)
        message_count += 1

    return WorkspaceRestoreResult(
        programmes=len(programme_map), recon_results=len(recon_map), findings=len(finding_map), evidence=evidence_count,
        burp_captures=len(capture_map), research_sessions=len(session_map), research_tasks=task_count,
        analysis_runs=analysis_count, conversations=len(conversation_map), conversation_messages=message_count,
        message="Workspace backup appended with new local IDs. Existing records were not replaced.",
    )
