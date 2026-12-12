"""Unit tests for proposal email delivery (fake SMTP + outbox fallback).

    .venv\\Scripts\\python -m unittest discover -s backend\\tests -v
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings  # noqa: E402
from app.mailer import build_proposal_message, send_message  # noqa: E402

PROPOSAL = {
    "id": "prop-balanced",
    "name": "Balanced Platform",
    "tagline": "The steady middle path.",
    "summary": "A dependable platform for the whole dispatch team.",
    "scope": ["Core intake", "Scheduling"],
    "overall": 82,
    "recommended": True,
}
ESTIMATE = {
    "proposal_id": "prop-balanced",
    "timeline_weeks": 12,
    "team_size": 4,
    "cost_low": 90000,
    "cost_high": 140000,
    "confidence": 0.8,
}
APP_PASSWORD = "abcd efgh ijkl mnop"


def make_settings(data_dir: Path, password: str = "", port: int = 587) -> Settings:
    return Settings(
        data_dir=data_dir,
        smtp_host="smtp.gmail.com",
        smtp_port=port,
        smtp_user="miraclesanjana@gmail.com",
        smtp_password=password,
        mail_from="miraclesanjana@gmail.com",
        mail_to="miraclesanjana@gmail.com",
    )


def make_message(settings: Settings):
    return build_proposal_message(
        settings,
        recipient="miraclesanjana@gmail.com",
        project_name="Aurora HVAC Field Ops",
        run_id="run_test123",
        proposal=PROPOSAL,
        estimate=ESTIMATE,
        recommendation_note="Balanced is recommended.",
        attachments=[("strategy/proposals.md", b"# Proposals\n")],
    )


class BuildMessageTests(unittest.TestCase):
    def test_subject_headers_body_and_attachment(self):
        with tempfile.TemporaryDirectory() as tmp:
            message = make_message(make_settings(Path(tmp)))
        self.assertEqual(
            message["Subject"],
            "AgentForge proposal: Aurora HVAC Field Ops - Balanced Platform",
        )
        self.assertEqual(message["To"], "miraclesanjana@gmail.com")
        self.assertIn("miraclesanjana@gmail.com", message["From"])
        body = message.get_body(preferencelist=("plain",)).get_content()
        self.assertIn("Balanced Platform", body)
        self.assertIn("$90,000-$140,000", body)
        self.assertIn("12 weeks", body)
        self.assertIn("Balanced is recommended.", body)
        attachments = list(message.iter_attachments())
        self.assertEqual(len(attachments), 1)
        self.assertEqual(attachments[0].get_filename(), "proposals.md")


class SendMessageTests(unittest.TestCase):
    def test_outbox_fallback_when_password_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings = make_settings(Path(tmp), password="")
            result = send_message(settings, make_message(settings), "run_test123")
            self.assertEqual(result["status"], "saved")
            saved = Path(result["outbox_path"])
            self.assertTrue(saved.exists())
            self.assertIn("Balanced Platform", saved.read_text(errors="ignore"))

    def test_fake_smtp_success_strips_app_password_spaces(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings = make_settings(Path(tmp), password=APP_PASSWORD)
            with patch("app.mailer.smtplib.SMTP") as smtp_cls:
                server = smtp_cls.return_value
                result = send_message(settings, make_message(settings), "run_test123")
            self.assertEqual(result["status"], "sent")
            smtp_cls.assert_called_once_with("smtp.gmail.com", 587, timeout=20)
            server.starttls.assert_called_once()
            server.login.assert_called_once_with(
                "miraclesanjana@gmail.com", APP_PASSWORD.replace(" ", "")
            )
            server.send_message.assert_called_once()
            server.quit.assert_called_once()
            self.assertEqual(list(Path(tmp, "outbox").glob("*.eml")), [])

    def test_port_465_uses_ssl(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings = make_settings(Path(tmp), password=APP_PASSWORD, port=465)
            with patch("app.mailer.smtplib.SMTP_SSL") as ssl_cls:
                result = send_message(settings, make_message(settings), "run_test123")
            self.assertEqual(result["status"], "sent")
            ssl_cls.assert_called_once_with("smtp.gmail.com", 465, timeout=20)
            ssl_cls.return_value.starttls.assert_not_called()

    def test_smtp_failure_saves_outbox_and_scrubs_password(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings = make_settings(Path(tmp), password=APP_PASSWORD)
            with patch(
                "app.mailer.smtplib.SMTP",
                side_effect=Exception(f"535 auth failed for {APP_PASSWORD}"),
            ):
                result = send_message(settings, make_message(settings), "run_test123")
            self.assertEqual(result["status"], "failed")
            self.assertNotIn(APP_PASSWORD, result["detail"])
            self.assertNotIn(APP_PASSWORD.replace(" ", ""), result["detail"])
            self.assertTrue(Path(result["outbox_path"]).exists())


if __name__ == "__main__":
    unittest.main()
