# BugBounty AI user guide

## Start the application

```powershell
cd C:\Users\siwal\Documents\Codex\2026-12-23\c-users-siwal-bugbountyai\BugBountyAI
python -m uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/dashboard`.

## Recommended workflow

1. Create a programme and record allowed and excluded assets.
2. Add only manually observed or authorised imported reconnaissance results.
3. Record a finding with exact evidence. New findings remain drafts.
4. Attach evidence and validate it manually.
5. Generate a severity suggestion, then accept or override it yourself.
6. Open the generated report and review it before submitting it to a programme.
7. Use automation plans only for approved, scope-bound future integrations.

## Assistant

The assistant answers questions from stored programme, recon, finding, and research-session records. The dashboard persists each chat as a local conversation after the first message. Start a new chat when switching programmes. It is grounded by design and will not invent a target, vulnerability, or evidence.

## Import approved scope text

Use the dashboard Import scope button or the scope text endpoint with a pasted, approved scope definition. Use In scope and Out of scope headings, or plus and minus prefixes. The importer never fetches external URLs; review the resulting programme before using it.

## Research sessions

Create a research session for a programme to keep one objective, optional in-scope asset, notes, and a safe task checklist together. A new session creates tasks for scope review, passive observations, capture analysis, manual hypothesis verification, evidence validation, and report drafting. Mark tasks complete only after you perform and review the work yourself. Sessions are planning and evidence-management records; they do not execute arbitrary security tools.

## Research toolbox

Open the Research toolbox section in the dashboard after creating a programme. It is a controlled launcher and tool-status panel, not an automatic installer or an unrestricted shell.

1. Select a programme and enter one asset already listed as allowed by that programme.
2. Refresh the toolbox status. `Built in` is available immediately; `Ready` means the executable is already installed on this machine; `Not installed` means the app will not install it for you.
3. Select a tool and use Preview command to inspect the exact fixed command or manual guide.
4. Review the programme rules, target, rate limits, and authorization. Tick the one-run approval box only when the run is authorized.
5. For the built-in HTTP baseline, the button creates a planned scan job, then approves it, then runs one low-impact GET request. For `httpx` or `subfinder`, the approved fixed adapter runs only when that utility is already available.
6. Review output in Recent tool runs. Treat output as research material that still needs human verification; it is not a vulnerability finding by itself.

The current catalog includes the built-in baseline, ProjectDiscovery `httpx`, `subfinder`, and manual-only `nuclei`, plus import/manual workflows for Burp Suite, Caido, crt.sh, Shodan, GitHub code search, and browser DevTools. No external binary, API key, proxy, or scan template is installed or stored automatically. High-impact tools remain disabled until a future release has a separately reviewed integration and authorization model.

## Safety boundary

This application does not perform arbitrary scanning. Any future automation worker must check programme scope, exclusions, programme restrictions, and human approval before execution.

## Connect Burp Suite (passive import only)

Use Burp Suite HTTP history or a local extension to POST a selected capture to the application. Replace PROGRAMME_ID and use an asset already in that programme scope:

    curl.exe -X POST http://127.0.0.1:8000/integrations/burp/captures ^
      -H "Content-Type: application/json" ^
      -d "{\"programme_id\":1,\"asset\":\"app.example.com\",\"method\":\"GET\",\"url\":\"https://app.example.com/account\",\"status_code\":200,\"request\":\"GET /account HTTP/1.1\\nHost: app.example.com\",\"response\":\"HTTP/1.1 200 OK\\n\\nObserved response\",\"notes\":\"Imported from Burp HTTP history\"}"

The importer stores the capture as unreviewed, rejects out-of-scope assets, and redacts common cookies and authorization headers. It does not run Burp scans or send requests.

The dashboard also provides a manual Burp capture form and a stored-capture review table. Analysis buttons inspect only records already imported into SQLite.
## Analyze an imported Burp capture

After importing a capture, call POST /analysis/burp-captures/{capture_id}. The system checks the stored response for limited signals and creates prefilled findings as drafts. Review the candidate, evidence, scope, and programme rules before moving it to triage. A clean response may produce zero candidates.

The dashboard can also analyze all stored captures for a selected programme. This is a local review of already imported evidence; it does not crawl, scan, or send new requests. Re-running analysis does not duplicate draft candidates for the same capture.

The Findings table now offers “Attach candidate evidence” for imported-capture candidates. This copies the stored candidate excerpt into a separate unreviewed evidence record. Validate it yourself before moving a finding toward reporting. The Analysis history table records each local run and the number of draft candidates it created.

Use `GET /transfer/workspace` to create a JSON backup of the local workspace. It is an archival snapshot and should be stored securely because it may contain captured request/response material and assistant conversation text.

The report icons download Markdown files for individual findings and whole programmes. These files are drafts and still require scope, evidence, impact, and programme-policy review.

The assistant can summarize stored passive captures, evidence-validation status, and analysis history. It still does not fetch supplied links or invent findings.

To restore a backup, POST the JSON returned by `GET /transfer/workspace` to `POST /transfer/workspace`. Restore is append-only and remaps IDs, so it does not delete or overwrite current records. Use `limit` and `offset` when listing large programmes, findings, reconnaissance results, or captures.

When importing a capture, optionally link it to a matching research session. The session must belong to the selected programme and, when the session has a focus asset, the capture asset must match it. Use the programme report icon in the dashboard to open `GET /reports/programmes/{id}`. Analysis history is available from `GET /analysis/runs?programme_id=<id>`.

## Local release checklist

Copy `.env.example` to `.env` for local configuration. Set `BUGBOUNTY_API_KEY` before exposing the application beyond the local machine. Run `python -m unittest discover -s tests -q` and `python -m compileall -q app main.py` before sharing or publishing the repository. Never commit `.env`, databases, credentials, or real Burp captures.
