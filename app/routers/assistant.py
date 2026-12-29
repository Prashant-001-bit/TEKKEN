from fastapi import APIRouter, HTTPException, Query, status

from app.repositories import analysis, assistant as assistant_repository
from app.repositories import evidence, findings, integrations, programmes, recon, research
from app.services import toolbox as toolbox_service
from app.schemas.assistant import (
    AssistantAnswer,
    AssistantQuestion,
    ConversationCreate,
    ConversationMessageRead,
    ConversationRead,
)

router = APIRouter(prefix="/assistant", tags=["Research Assistant"])


@router.post("/conversations", response_model=ConversationRead, status_code=status.HTTP_201_CREATED)
def create_conversation(payload: ConversationCreate) -> ConversationRead:
    if payload.programme_id and programmes.get_programme(payload.programme_id) is None:
        raise HTTPException(404, f"Programme {payload.programme_id} was not found")
    return assistant_repository.create_conversation(payload)


@router.get("/conversations", response_model=list[ConversationRead])
def list_conversations(programme_id: int | None = Query(default=None, gt=0)) -> list[ConversationRead]:
    if programme_id and programmes.get_programme(programme_id) is None:
        raise HTTPException(404, f"Programme {programme_id} was not found")
    return assistant_repository.list_conversations(programme_id)


@router.get("/conversations/{conversation_id}/messages", response_model=list[ConversationMessageRead])
def list_messages(conversation_id: int) -> list[ConversationMessageRead]:
    if assistant_repository.get_conversation(conversation_id) is None:
        raise HTTPException(404, f"Conversation {conversation_id} was not found")
    return assistant_repository.list_messages(conversation_id)


@router.post("/ask", response_model=AssistantAnswer)
def ask_assistant(question: AssistantQuestion) -> AssistantAnswer:
    text = question.question.casefold()
    conversation = None
    if question.conversation_id:
        conversation = assistant_repository.get_conversation(question.conversation_id)
        if conversation is None:
            raise HTTPException(404, f"Conversation {question.conversation_id} was not found")
        if question.programme_id and conversation.programme_id and question.programme_id != conversation.programme_id:
            raise HTTPException(422, "Conversation programme does not match the selected programme")
    programme_id = question.programme_id or (conversation.programme_id if conversation else None)
    programme = programmes.get_programme(programme_id) if programme_id else None
    if programme_id and programme is None:
        raise HTTPException(404, f"Programme {programme_id} was not found")
    programme_items = [programme] if programme else programmes.list_programmes()
    sources: list[str] = []
    if any(greeting in text.split() for greeting in ("hi", "hello", "hey", "yo")):
        answer = "Hey! I’m BugBounty AI. I can help you work through authorised scope, recon, imported evidence, findings, and the next safe manual step. What are you looking at?"
    elif any(phrase in text for phrase in ("thank you", "thanks", "thx")):
        answer = "You’re welcome. Keep the target in programme scope and bring me the next observation whenever you’re ready."
    elif any(phrase in text for phrase in ("what can you do", "how can you help", "your capabilities", "what are you")):
        answer = "I’m your evidence-first research partner. I can explain programme scope, organize recon, review imported Burp evidence, summarize draft findings, show tool availability, and suggest safe manual checks. I won’t invent a vulnerability or run an unapproved target action."
    elif any(word in text for word in ("tool", "scanner", "scan", "subfinder", "httpx", "nuclei", "shodan", "crt.sh", "crtsh")) or ("burp" in text and any(word in text for word in ("connect", "import", "integrat", "suite"))):
        tools = toolbox_service.list_tools()
        ready = [item.name for item in tools if item.status in {"ready", "built_in", "import_only"}]
        unavailable = [item.name for item in tools if item.status == "not_installed"]
        manual = [item.name for item in tools if item.status == "manual_only"]
        lines = ["Absolutely — the toolbox is visible in the dashboard and stays scope-gated."]
        lines.append("Available now: " + (", ".join(ready) if ready else "none detected"))
        if unavailable:
            lines.append("Not installed on this machine: " + ", ".join(unavailable))
        if manual:
            lines.append("Manual-only: " + ", ".join(manual))
        lines.append("Select a programme and approved asset before previewing or running a command. High-impact tools remain disabled until you deliberately configure and approve them.")
        answer = "\n".join(lines)
    elif any(word in text for word in ("scope", "asset", "allowed", "excluded")):
        lines = []
        for item in programme_items:
            lines.append(f"{item.name}: allowed={', '.join(item.allowed_assets)}; excluded={', '.join(item.excluded_assets) or 'none'}")
            sources.append(f"programme:{item.id}")
        answer = "Stored programme scope:\n" + ("\n".join(lines) if lines else "No programmes are stored.")
    elif any(word in text for word in ("finding", "vulnerability", "severity")):
        items = findings.list_findings(programme_id)
        lines = [f"#{item.id} {item.title} [{item.severity}/{item.status}] on {item.asset}" for item in items]
        sources = [f"finding:{item.id}" for item in items]
        answer = "Stored findings:\n" + ("\n".join(lines) if lines else "No findings are stored for this scope.")
    elif any(word in text for word in ("recon", "result", "endpoint", "subdomain")):
        items = recon.list_results(programme_id)
        lines = [f"#{item.id} {item.asset} ({item.result_type}): {item.value} [{item.review_status}]" for item in items]
        sources = [f"recon:{item.id}" for item in items]
        answer = "Stored reconnaissance results:\n" + ("\n".join(lines) if lines else "No reconnaissance results are stored for this scope.")
    elif any(word in text for word in ("capture", "burp", "request", "response")):
        captures = integrations.list_burp_captures(programme_id)
        lines = [f"#{item.id} {item.method} {item.url} [{item.status_code}] on {item.asset} ({item.review_status})" for item in captures[:100]]
        sources = [f"capture:{item.id}" for item in captures[:100]]
        answer = "Stored passive captures:\n" + ("\n".join(lines) if lines else "No imported Burp captures are stored for this scope.")
    elif any(word in text for word in ("evidence", "validated", "proof")):
        scope_findings = findings.list_findings(programme_id)
        lines = []
        for item in scope_findings[:100]:
            items = evidence.list_evidence(item.id)
            validated = sum(record.status == "validated" for record in items)
            lines.append(f"Finding #{item.id} {item.title}: {validated}/{len(items)} evidence items validated")
            sources.extend(f"evidence:{record.id}" for record in items[:10])
        answer = "Stored evidence status:\n" + ("\n".join(lines) if lines else "No findings or evidence are stored for this scope.")
    elif any(word in text for word in ("analysis", "candidate", "run")):
        runs = analysis.list_runs(programme_id)
        lines = [f"Run #{item.id} {'capture ' + str(item.capture_id) if item.capture_id else 'programme batch'}: {item.candidates_created} draft candidate(s), {item.status}" for item in runs[:100]]
        sources = [f"analysis-run:{item.id}" for item in runs[:100]]
        answer = "Stored analysis history:\n" + ("\n".join(lines) if lines else "No analysis runs are stored for this scope.")
    elif any(word in text for word in ("next", "task", "session", "workflow", "plan")):
        sessions = research.list_sessions(programme_id)
        lines = []
        for item in sessions:
            tasks = research.list_tasks(item.id)
            remaining = [task for task in tasks if task.status not in {"done", "skipped"}]
            next_task = remaining[0].title if remaining else "All recorded tasks are complete"
            lines.append(f"#{item.id} {item.name} [{item.status}] next: {next_task}")
            sources.append(f"research-session:{item.id}")
            sources.extend(f"research-task:{task.id}" for task in remaining[:1])
        answer = "Research workflow status — start with scope and automation rules, then move through the recorded manual tasks:\n" + ("\n".join(lines) if lines else "No research session exists yet. Create one to get a scope-bound manual workflow.")
    else:
        answer = "I can help with that. Tell me whether you want to discuss scope, recon, Burp evidence, findings, tools, or the next manual research step. I’ll use stored project data when it exists and clearly label anything you supplied but the app has not verified."
    if question.context.strip():
        sources.append("user-context")
        answer += "\n\nI received your supplied scope/link context. I have not fetched or verified those links; import authorised HTTP evidence or Burp captures before treating them as confirmed facts."
    if conversation:
        assistant_repository.add_message(conversation.id, "user", question.question, [])
        assistant_repository.add_message(conversation.id, "assistant", answer, sources)
    return AssistantAnswer(answer=answer, sources=sources, conversation_id=conversation.id if conversation else None)
