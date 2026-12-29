# BugBounty AI

BugBounty AI is an authorised security-research management workspace. The current MVP provides programme scope management with explicit allowed and excluded assets, automation-policy notes, human-review guardrails, and a local dashboard.

## Current capabilities

- Create, list, search, read, update, and delete programmes.
- Validate required fields, asset lists, duplicates, and allowed/excluded overlap.
- Filter programmes by active, paused, or archived status.
- Persist programme data in SQLite.
- Use the dashboard at `/dashboard` or the OpenAPI UI at `/docs`.

## Local setup

From PowerShell:

```powershell
Clone the repository:
git clone https://github.com/Prashant-001-bit/TEKKEN.git

Enter the folder:
cd TEKKEN

Install dependencies:
python -m pip install -r requirements-dev.txt

Run TEKKEN:
python -m uvicorn main:app --reload

Open `http://127.0.0.1:8000/dashboard`.

The database defaults to `bugbounty.db`. To use a separate database, set `BUGBOUNTY_DB_PATH` before starting the server:

```powershell
$env:BUGBOUNTY_DB_PATH = "C:\path\to\bugbounty-dev.db"
python -m uvicorn main:app --reload
```

## Testing

```powershell
python -m pytest -q
```

The test suite uses temporary databases and does not modify the development database.

## API endpoints

- `GET /health` — service health check
- `GET /programmes` — list, search, and filter programmes
- `POST /programmes` — create a programme
- `GET /programmes/{id}` — read one programme
- `PUT/PATCH /programmes/{id}` — update a programme
- `DELETE /programmes/{id}` — delete a programme
- `GET /recon-results` — list manually entered/imported results
- `POST /recon-results` — add an in-scope result with source provenance
- `PATCH /recon-results/{id}` — update review status or confidence
- `DELETE /recon-results/{id}` — delete a result

## Security boundaries

This project is for authorised security research only. It does not autonomously scan arbitrary targets. Programme scope and exclusions must be recorded before research results are associated with a programme, and human approval remains required for security decisions. Future AI features must cite supplied evidence and must never fabricate findings.

### Vulnerability Intelligence

Findings are human-reviewed records linked to an in-scope programme and optionally to a reconnaissance result. The API validates scope, evidence ownership, severity, confidence, and workflow status.

- POST /findings
- GET /findings?programme_id=&status=&severity=
- GET /findings/{id}
- PATCH /findings/{id}
- DELETE /findings/{id}

### Evidence Validator

Evidence is attached to a finding and remains unreviewed until a human validates or rejects it. The platform stores the supplied content and provenance; it does not invent or independently certify evidence.

- POST /evidence
- GET /evidence?finding_id=&status=
- GET /evidence/{id}
- PATCH /evidence/{id}
- DELETE /evidence/{id}
### Severity Assessment Assistant

The assistant produces a transparent severity suggestion from impact, exploitability, scope breadth, and user interaction. It never makes the final decision automatically; a human must accept or override the suggestion.

- POST /severity-assessments
- GET /severity-assessments?finding_id=
- POST /severity-assessments/{id}/decision

### Report Generator

`GET /reports/findings/{id}` generates a Markdown report from the stored finding and attached evidence. Evidence validation states are preserved, and the report explicitly requires human review before submission.

### Audit, transfer, and grounded assistant

Persistent assistant conversations are available for local research history. The dashboard can also parse pasted approved scope text, import selected Burp captures, review stored capture records, and analyze stored evidence in bulk. These workflows do not fetch external links or send new target requests.

- `GET /audit` — review mutation history
- `GET/POST /transfer/programmes` — export or import programme definitions
- `POST /assistant/ask` — answer questions from stored scope, recon, and finding records only

The assistant is intentionally grounded and does not scan targets, invent findings, or fabricate evidence.

### Safe automation plans

- `POST /automation/plans` — create a scope-checked plan
- `GET /automation/plans` — list plans
- `POST /automation/plans/{id}/approve` — explicitly approve a plan

Automation plans do not autonomously scan arbitrary targets. They are limited to recorded programme scope and require human approval before any future worker/integration could execute them.

### Research sessions and task orchestration

Research sessions organize work around one programme objective and an optional in-scope asset. Creating a session generates a safe, auditable workflow of scope review, passive collection, capture analysis, hypothesis verification, evidence validation, and report drafting. These are planning records only; they do not execute tools or contact targets.

- `POST /research-sessions`
- `GET /research-sessions?programme_id=`
- `PATCH /research-sessions/{id}`
- `GET/POST /research-sessions/{id}/tasks`
- `PATCH /research-sessions/tasks/{id}`

### Burp Suite passive integration

- `POST /integrations/burp/captures` — import one explicitly selected HTTP capture
- `GET /integrations/burp/captures?programme_id=` — review imported captures

Send Burp HTTP history data to the import endpoint from a local Burp extension, script, or API client. The importer checks programme scope and redacts common `Authorization`, `Cookie`, `Set-Cookie`, and API-key headers before storage. It is passive/import-only and does not control Burp or launch scans.

### Research toolbox

The dashboard's Research toolbox detects locally available utilities and exposes only fixed, scope-checked adapters. It does not download or install security tools automatically.

- Built-in HTTP baseline: one approved GET request through the planned → approved → run workflow.
- ProjectDiscovery `httpx` and `subfinder`: executable adapters appear as `ready` only when the operator has already installed them; commands, targets, and flags are fixed by the application.
- `nuclei`: catalogued as high risk but manual-only in this release; BugBounty AI cannot launch or install it.
- Burp Suite and Caido: import-only workflows; the application does not control either proxy or launch scans.
- crt.sh, Shodan, GitHub code search, and browser DevTools: manual guides only, with no API keys stored by the application.

Toolbox endpoints:

- `GET /toolbox/tools` — inspect tool status, risk, and safety notes.
- `POST /toolbox/commands` — preview the fixed command or manual guide for an approved programme asset.
- `POST /toolbox/runs` — run an enabled adapter only with `human_approved: true`.
- `GET /toolbox/runs?programme_id=` — review local run history and captured output.

Every executable target must belong to the selected programme, must not be explicitly excluded, and must not be a loopback, private, link-local, reserved, multicast, or metadata address. The toolbox rejects arbitrary shell commands and arbitrary flags. Review the programme policy and obtain authorization before using any external utility.

### AI-assisted candidate analysis

The dashboard can analyze all stored Burp captures for one programme through the analysis batch endpoint. It only reviews already imported evidence, creates draft candidates, and does not make new network requests. Re-running analysis does not duplicate candidates for the same capture.

- `POST /analysis/burp-captures/{id}` — inspect one stored capture and create draft candidates

Analysis uses only the imported response. It looks for a small set of review signals such as verbose 5xx diagnostics, permissive CORS headers, and sensitive-data labels. Every result is a draft, includes the observed signal, and must be manually verified before triage or reporting.

### Authorized baseline scans

- `POST /scope-import/programme` — import an approved programme scope definition
- `POST /scan-jobs` — create a scope-checked planned job
- `POST /scan-jobs/{id}/approve` — explicitly approve the job
- `POST /scan-jobs/{id}/run` — run one low-impact HTTP baseline check

The baseline check makes one normal GET request to the approved asset, records status and selected security headers, and does not fuzz, exploit, brute-force, crawl, or follow arbitrary targets. Keep the target inside the programme rules and respect the programme's rate limits and automation policy.

### Optional API protection

For a shared or deployed instance, set `BUGBOUNTY_API_KEY`. Protected API requests must include either `Authorization: Bearer <key>` or `X-API-Key: <key>`. If the variable is unset, the local MVP remains open for local development.

### Workspace backup and report downloads

- `GET /transfer/workspace` exports a read-only JSON snapshot of programmes, recon, findings, evidence, Burp captures, research tasks, analysis history, and local assistant conversations.
- `GET /reports/findings/{id}/markdown` downloads one Markdown report.
- `GET /reports/programmes/{id}/markdown` downloads a programme-level Markdown report bundle.
- Analysis candidates can be promoted into unreviewed evidence with `POST /findings/{id}/promote-candidate-evidence`; a human must validate that evidence before reporting.

Baseline checks reject loopback, private, link-local, reserved, multicast, and metadata hosts, refuse embedded URL credentials, and do not follow redirects away from the explicitly approved URL.

Finding status transitions to `accepted` or `resolved` now require at least one separately stored evidence item with status `validated`. Large programme, finding, recon, and capture lists support `limit` and `offset` query parameters.

Workspace restore is append-only: `POST /transfer/workspace` validates the complete snapshot and creates new local IDs without replacing existing records. Treat backups as sensitive because they may contain captured HTTP material and assistant conversations.

### Next-stage workflow features

- `GET /reports/programmes/{id}` generates a programme-level Markdown report bundle.
- Burp captures can be linked to a matching research session.
- `GET /analysis/runs?programme_id=` exposes local analysis history and candidate counts.
- Copy `.env.example` to `.env` for local configuration; never commit `.env`, databases, credentials, or real captures.
