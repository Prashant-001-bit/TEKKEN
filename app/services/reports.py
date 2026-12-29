"""Evidence-backed report generation."""

from datetime import datetime, timezone

from fastapi import HTTPException

from app.repositories import evidence as evidence_repository
from app.repositories import findings as finding_repository
from app.repositories import programmes as programme_repository
from app.schemas.reports import FindingReport, ProgrammeReport


def generate_finding_report(finding_id: int) -> FindingReport:
    finding = finding_repository.get_finding(finding_id)
    if finding is None:
        raise HTTPException(404, f"Finding {finding_id} was not found")
    evidence = evidence_repository.list_evidence(finding_id)
    validated = [item for item in evidence if item.status == "validated"]
    evidence_blocks = []
    for item in evidence:
        evidence_blocks.append(
            f"### {item.title}\n\n- Kind: {item.kind}\n- Source: {item.source}\n- Validation: {item.status}\n\n```text\n{item.content}\n```"
        )
    evidence_text = "\n\n".join(evidence_blocks) or "No evidence has been attached."
    markdown = f"""# {finding.title}

## Summary

- Asset: {finding.asset}
- Vulnerability type: {finding.vulnerability_type}
- Severity: {finding.severity}
- Confidence: {finding.confidence}
- Status: {finding.status}

## Description

{finding.description}

## Impact

{finding.impact}

## Remediation

{finding.remediation or "No remediation guidance recorded."}

## Evidence

{evidence_text}

## Review note

This report contains only information recorded in BugBounty AI. Human validation is required before submission to a programme.
"""
    return FindingReport(
        finding_id=finding.id,
        title=finding.title,
        validated_evidence_count=len(validated),
        markdown=markdown,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


def generate_programme_report(programme_id: int) -> ProgrammeReport:
    programme = programme_repository.get_programme(programme_id)
    if programme is None:
        raise HTTPException(404, f"Programme {programme_id} was not found")
    findings = finding_repository.list_findings(programme_id=programme_id)
    sections: list[str] = [
        f"# BugBounty AI research bundle: {programme.name}",
        "",
        "## Programme scope",
        "",
        f"- Platform: {programme.platform}",
        f"- Status: {programme.status}",
        f"- Allowed assets: {', '.join(programme.allowed_assets)}",
        f"- Excluded assets: {', '.join(programme.excluded_assets) or 'None recorded'}",
        "",
        "## Findings",
        "",
    ]
    validated_total = 0
    if not findings:
        sections.append("No findings have been recorded for this programme.")
    for finding in findings:
        evidence = evidence_repository.list_evidence(finding.id)
        validated_count = sum(item.status == "validated" for item in evidence)
        validated_total += validated_count
        sections.extend([
            f"### {finding.title}",
            "",
            f"- Finding ID: {finding.id}",
            f"- Asset: {finding.asset}",
            f"- Type: {finding.vulnerability_type}",
            f"- Severity: {finding.severity}",
            f"- Confidence: {finding.confidence}",
            f"- Workflow status: {finding.status}",
            f"- Validated evidence items: {validated_count}/{len(evidence)}",
            "",
            "#### Description",
            "",
            finding.description,
            "",
            "#### Impact",
            "",
            finding.impact,
            "",
            "#### Remediation",
            "",
            finding.remediation or "No remediation guidance recorded.",
            "",
        ])
    sections.extend([
        "## Review boundary",
        "",
        "This bundle contains only records stored in BugBounty AI. It is a working draft, not proof of a vulnerability. Human validation, programme-policy review, and final submission decisions remain required.",
    ])
    return ProgrammeReport(
        programme_id=programme.id,
        programme_name=programme.name,
        finding_count=len(findings),
        validated_evidence_count=validated_total,
        markdown="\n".join(sections),
        generated_at=datetime.now(timezone.utc).isoformat(),
    )
