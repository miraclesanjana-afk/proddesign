"""Proposal email delivery via SMTP (stdlib only).

Sends through the configured SMTP server (Gmail by default, STARTTLS on
587 or implicit TLS on 465). When SMTP is not configured — or delivery
fails — the message is saved as an .eml file under ``data/outbox/`` so a
missing/broken credential never looks like a silent success.
"""

from __future__ import annotations

import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from .config import Settings


def _scrub(text: str, settings: Settings) -> str:
    """Remove the SMTP password (raw or space-stripped) from any message."""
    cleaned = text
    for secret in {settings.smtp_password, "".join(settings.smtp_password.split())}:
        if secret:
            cleaned = cleaned.replace(secret, "***")
    return cleaned[:300]


def build_proposal_message(
    settings: Settings,
    *,
    recipient: str,
    project_name: str,
    run_id: str,
    proposal: dict[str, Any],
    estimate: dict[str, Any] | None,
    recommendation_note: str,
    attachments: list[tuple[str, bytes]],
) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = f"AgentForge proposal: {project_name} - {proposal.get('name', 'Proposal')}"
    message["From"] = f"AgentForge <{settings.mail_from}>"
    message["To"] = recipient

    lines = [
        f"Hello,",
        "",
        f"Here is the AgentForge design proposal for \"{project_name}\".",
        "",
        f"Proposal: {proposal.get('name', '')}",
    ]
    if proposal.get("tagline"):
        lines.append(str(proposal["tagline"]))
    if proposal.get("recommended"):
        lines.append("(Recommended proposal)")
    if proposal.get("summary"):
        lines += ["", str(proposal["summary"])]
    scope = proposal.get("scope") or []
    if scope:
        lines += ["", "Scope:"]
        lines += [f"- {item}" for item in scope[:12]]
    if estimate:
        lines += [
            "",
            "Estimate:",
            f"- Timeline: ~{estimate.get('timeline_weeks')} weeks · team of {estimate.get('team_size')}",
            f"- Cost: ${estimate.get('cost_low', 0):,.0f}-${estimate.get('cost_high', 0):,.0f}"
            if isinstance(estimate.get("cost_low"), (int, float))
            else f"- Cost: {estimate.get('cost_low')}-{estimate.get('cost_high')}",
        ]
        if isinstance(estimate.get("confidence"), (int, float)):
            lines.append(f"- Confidence: {int(estimate['confidence'] * 100)}%")
    if proposal.get("overall") is not None:
        lines += ["", f"Overall score: {proposal['overall']}/100"]
    if recommendation_note:
        lines += ["", "Recommendation:", "", recommendation_note]
    lines += [
        "",
        f"Run: {run_id}",
        "Open the AgentForge workspace to inspect the full artifact bundle",
        "(PRD, proposals, estimates, RAG plan, workflow and interactive demo)",
        "and to accept the proposal at the review gate.",
        "",
        "- AgentForge",
    ]
    message.set_content("\n".join(lines))

    for filename, content in attachments:
        message.add_attachment(
            content,
            maintype="text",
            subtype="markdown",
            filename=Path(filename).name,
        )
    return message


def save_to_outbox(settings: Settings, message: EmailMessage, run_id: str) -> Path:
    settings.outbox_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    path = settings.outbox_dir / f"{run_id}-{stamp}.eml"
    path.write_bytes(message.as_bytes())
    return path


def send_message(settings: Settings, message: EmailMessage, run_id: str) -> dict[str, Any]:
    """Send via SMTP, falling back to the outbox. Returns a status dict.

    status is one of: "sent" | "saved" (SMTP not configured) | "failed"
    (SMTP configured but delivery failed; message saved to outbox).
    """
    recipient = str(message["To"])
    if not settings.smtp_configured:
        path = save_to_outbox(settings, message, run_id)
        return {
            "status": "saved",
            "detail": "SMTP is not configured; proposal saved to the outbox instead of sent.",
            "outbox_path": str(path),
            "recipient": recipient,
        }
    password = "".join(settings.smtp_password.split())
    try:
        if settings.smtp_use_ssl:
            server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=20)
            server.login(settings.smtp_user, password)
        else:
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20)
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(settings.smtp_user, password)
        try:
            server.send_message(message)
        finally:
            server.quit()
    except Exception as exc:  # noqa: BLE001 - delivery failure must not kill the request
        path = save_to_outbox(settings, message, run_id)
        return {
            "status": "failed",
            "detail": _scrub(f"{type(exc).__name__}: {exc}", settings),
            "outbox_path": str(path),
            "recipient": recipient,
        }
    return {
        "status": "sent",
        "detail": f"Delivered via {settings.smtp_host}:{settings.smtp_port} to {recipient}.",
        "outbox_path": None,
        "recipient": recipient,
    }
