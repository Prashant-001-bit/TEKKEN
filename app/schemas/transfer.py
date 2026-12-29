from pydantic import BaseModel, Field

from app.schemas.analysis import AnalysisRunRead
from app.schemas.assistant import ConversationMessageRead, ConversationRead
from app.schemas.evidence import EvidenceRead
from app.schemas.findings import FindingRead
from app.schemas.integrations import BurpCaptureRead
from app.schemas.programmes import ProgrammeCreate, ProgrammeRead
from app.schemas.recon import ReconResultRead
from app.schemas.research import ResearchSessionRead, ResearchTaskRead


class ProgrammeExport(BaseModel):
    version: str = "1"
    programmes: list[ProgrammeRead]


class ProgrammeImport(BaseModel):
    programmes: list[ProgrammeCreate] = Field(min_length=1, max_length=1000)


class WorkspaceExport(BaseModel):
    version: str = "1"
    exported_at: str
    programmes: list[ProgrammeRead]
    recon_results: list[ReconResultRead]
    findings: list[FindingRead]
    evidence: list[EvidenceRead]
    burp_captures: list[BurpCaptureRead]
    research_sessions: list[ResearchSessionRead]
    research_tasks: list[ResearchTaskRead]
    analysis_runs: list[AnalysisRunRead]
    conversations: list[ConversationRead]
    conversation_messages: list[ConversationMessageRead]


class WorkspaceRestoreResult(BaseModel):
    programmes: int
    recon_results: int
    findings: int
    evidence: int
    burp_captures: int
    research_sessions: int
    research_tasks: int
    analysis_runs: int
    conversations: int
    conversation_messages: int
    message: str
