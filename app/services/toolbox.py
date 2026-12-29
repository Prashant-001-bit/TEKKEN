"""Scope-gated adapters for local security research tools.

The toolbox never accepts a free-form shell command. Every executable and flag
is defined here, every target is checked against a programme, and higher-risk
tools stay catalogued but disabled until they are deliberately configured.
"""

import ipaddress
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from urllib.parse import urlparse

from fastapi import HTTPException

from app.repositories import programmes as programme_repository
from app.repositories import toolbox as toolbox_repository
from app.schemas.toolbox import ToolCommandRead, ToolInfo, ToolRunRead, ToolRunRequest
from app.services.scope import is_asset_in_scope


@dataclass(frozen=True)
class _ToolSpec:
    id: str
    name: str
    description: str
    category: str
    executable: str | None
    risk: str
    command_hint: str
    safety_note: str
    execution_enabled: bool = False
    import_only: bool = False


_TOOLS = (
    _ToolSpec(
        "baseline_http",
        "Built-in HTTP baseline",
        "One approved GET request that records status and selected security headers.",
        "Safe baseline",
        None,
        "low",
        "POST /scan-jobs → approve → run",
        "Requires a scope-checked scan job and explicit approval.",
    ),
    _ToolSpec(
        "httpx",
        "ProjectDiscovery httpx",
        "Identify live HTTP services and collect structured response metadata.",
        "Recon",
        "httpx",
        "medium",
        "httpx -u <approved-asset> -json -silent -no-color",
        "Runs only on an asset inside the selected programme scope; no arbitrary flags are accepted.",
        execution_enabled=True,
    ),
    _ToolSpec(
        "subfinder",
        "ProjectDiscovery subfinder",
        "Passive subdomain enumeration for an approved programme domain.",
        "Recon",
        "subfinder",
        "medium",
        "subfinder -d <approved-domain> -silent -json",
        "Passive enumeration still creates external provider traffic; run it only on authorised scope.",
        execution_enabled=True,
    ),
    _ToolSpec(
        "nuclei",
        "ProjectDiscovery nuclei",
        "Template-based vulnerability checks with potentially meaningful target impact.",
        "Validation",
        "nuclei",
        "high",
        "nuclei -u <approved-asset> -jsonl -no-interactsh",
        "Manual-only in this release. It is catalogued but cannot be installed or launched by BugBounty AI.",
    ),
    _ToolSpec(
        "burp",
        "Burp Suite",
        "Import explicitly selected requests and responses from Burp HTTP history.",
        "Proxy",
        None,
        "low",
        "POST /integrations/burp/captures",
        "Import-only. BugBounty AI does not control Burp or launch scans.",
        import_only=True,
    ),
    _ToolSpec(
        "caido",
        "Caido",
        "Import manually selected proxy evidence from Caido.",
        "Proxy",
        None,
        "low",
        "Use the Burp-compatible capture form",
        "Import-only until a reviewed Caido export adapter is added.",
        import_only=True,
    ),
    _ToolSpec(
        "crtsh",
        "crt.sh certificate search",
        "Passive certificate transparency lookup for an approved domain.",
        "Passive intelligence",
        None,
        "low",
        "https://crt.sh/?q=<approved-domain>&output=json",
        "No API key is stored. Review results and import only verified observations.",
    ),
    _ToolSpec(
        "shodan",
        "Shodan",
        "External asset intelligence using the operator's own Shodan account.",
        "External intelligence",
        "shodan",
        "medium",
        "shodan host <approved-ip-or-domain>",
        "Disabled until an operator configures their own API key and confirms usage.",
    ),
    _ToolSpec(
        "github_recon",
        "GitHub code search",
        "Search public repositories for programme-approved names and domains.",
        "External intelligence",
        None,
        "medium",
        "Use GitHub search with the approved programme name/domain",
        "No token is stored or sent by this app. Review public results manually.",
    ),
    _ToolSpec(
        "devtools",
        "Browser DevTools",
        "Manual network, console, storage, and DOM inspection in your browser.",
        "Manual review",
        None,
        "low",
        "Open DevTools → Network / Console",
        "Manual-only. Capture only evidence you personally observed.",
    ),
)

_TOOL_MAP = {tool.id: tool for tool in _TOOLS}


def _spec(tool_id: str) -> _ToolSpec:
    tool = _TOOL_MAP.get(tool_id)
    if tool is None:
        raise HTTPException(404, f"Tool {tool_id} is not in the approved toolbox")
    return tool


def _tool_status(tool: _ToolSpec) -> str:
    if tool.import_only:
        return "import_only"
    if tool.id == "baseline_http":
        return "built_in"
    if not tool.execution_enabled:
        return "manual_only"
    if tool.executable and not shutil.which(tool.executable):
        return "not_installed"
    if tool.executable:
        return "ready"
    return "manual_only"


def list_tools() -> list[ToolInfo]:
    return [
        ToolInfo(
            id=tool.id,
            name=tool.name,
            description=tool.description,
            category=tool.category,
            status=_tool_status(tool),
            risk=tool.risk,
            executable=tool.executable,
            command_hint=tool.command_hint,
            safety_note=tool.safety_note,
        )
        for tool in _TOOLS
    ]


def _validate_target(programme_id: int, asset: str) -> tuple[object, str, str]:
    programme = programme_repository.get_programme(programme_id)
    if programme is None:
        raise HTTPException(404, f"Programme {programme_id} was not found")
    normalized = asset if "://" in asset else f"https://{asset}"
    parsed = urlparse(normalized)
    hostname = (parsed.hostname or "").rstrip(".").casefold()
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or not hostname:
        raise HTTPException(422, "Tool targets must be valid HTTP or HTTPS hosts")
    if parsed.username or parsed.password:
        raise HTTPException(422, "Tool targets cannot contain embedded credentials")
    if not is_asset_in_scope(asset, programme.allowed_assets, programme.excluded_assets) and not is_asset_in_scope(hostname, programme.allowed_assets, programme.excluded_assets):
        raise HTTPException(422, "Tool target is outside the programme's allowed scope or explicitly excluded")
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        address = None
    if address and (address.is_loopback or address.is_private or address.is_link_local or address.is_reserved or address.is_multicast):
        raise HTTPException(422, "Tool targets cannot be loopback, private, link-local, reserved, or multicast addresses")
    return programme, normalized, hostname


def _command_for(tool: _ToolSpec, normalized: str, hostname: str) -> list[str]:
    if tool.id == "httpx":
        return [tool.executable or "httpx", "-u", normalized, "-json", "-silent", "-no-color"]
    if tool.id == "subfinder":
        return [tool.executable or "subfinder", "-d", hostname, "-silent", "-json"]
    raise HTTPException(409, f"{tool.name} is available as a guide, not an executable integration")


def preview_command(tool_id: str, programme_id: int, asset: str) -> ToolCommandRead:
    tool = _spec(tool_id)
    _, normalized, hostname = _validate_target(programme_id, asset)
    if tool.id in {"baseline_http", "httpx", "subfinder"}:
        if tool.id == "baseline_http":
            command = "Create a scan job, approve it, then run the built-in baseline"
        else:
            command = shlex.join(_command_for(tool, normalized, hostname))
    else:
        command = tool.command_hint.replace("<approved-asset>", normalized).replace("<approved-domain>", hostname)
    return ToolCommandRead(
        tool_id=tool.id,
        programme_id=programme_id,
        asset=asset,
        command=command,
        safety_note=tool.safety_note,
    )


def run_tool(payload: ToolRunRequest) -> ToolRunRead:
    tool = _spec(payload.tool_id)
    if not payload.human_approved:
        raise HTTPException(422, "Explicit human approval is required before a tool can run")
    if tool.id not in {"httpx", "subfinder"}:
        raise HTTPException(409, f"{tool.name} is not enabled for direct execution")
    if _tool_status(tool) != "ready":
        raise HTTPException(409, f"{tool.name} is not installed or available on this machine")
    _, normalized, hostname = _validate_target(payload.programme_id, payload.asset)
    command = _command_for(tool, normalized, hostname)
    command_text = shlex.join(command)
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
            shell=False,
        )
        output = (completed.stdout or completed.stderr or "").strip()[:20000]
        status = "completed" if completed.returncode == 0 else "failed"
        if not output:
            output = f"Process exited with code {completed.returncode}."
    except subprocess.TimeoutExpired:
        status = "failed"
        output = "Tool timed out after 60 seconds. Review the target and try a smaller, scope-bound run."
    except OSError as error:
        status = "failed"
        output = f"Tool could not be started: {type(error).__name__}."
    return toolbox_repository.create_run(
        tool.id,
        payload.programme_id,
        payload.asset,
        command_text,
        status,
        output,
    )


def list_runs(programme_id: int | None = None) -> list[ToolRunRead]:
    return toolbox_repository.list_runs(programme_id)
