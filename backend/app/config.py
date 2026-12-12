"""Runtime configuration, read from environment variables and an optional .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_env_file(path: Path) -> None:
    """Load KEY=VALUE pairs without overriding variables already in the environment."""
    if not path.exists():
        return
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value.strip())
    except (ValueError, AttributeError):
        return default


_DEFAULT_MAIL_ADDRESS = "miraclesanjana@gmail.com"


@dataclass(frozen=True)
class Settings:
    root: Path = ROOT
    data_dir: Path = field(
        default_factory=lambda: Path(os.getenv("AGENTFORGE_DATA_DIR", str(ROOT / "data"))).resolve()
    )
    llm_mode: str = field(default_factory=lambda: os.getenv("AGENTFORGE_LLM_MODE", "mock").strip().lower())
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", "").strip())
    openai_base_url: str = field(
        default_factory=lambda: os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    )
    openai_model: str = field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    # Email (proposal delivery). Password is a Gmail App Password; spaces are
    # stripped because Google displays it in groups of four characters.
    smtp_host: str = field(default_factory=lambda: os.getenv("SMTP_HOST", "smtp.gmail.com").strip() or "smtp.gmail.com")
    smtp_port: int = field(default_factory=lambda: _env_int("SMTP_PORT", 587))
    smtp_user: str = field(
        default_factory=lambda: (os.getenv("SMTP_USER") or os.getenv("MAIL_FROM") or _DEFAULT_MAIL_ADDRESS).strip()
    )
    smtp_password: str = field(default_factory=lambda: "".join(os.getenv("SMTP_PASSWORD", "").split()))
    mail_from: str = field(
        default_factory=lambda: (os.getenv("MAIL_FROM") or os.getenv("SMTP_USER") or _DEFAULT_MAIL_ADDRESS).strip()
    )
    mail_to: str = field(default_factory=lambda: (os.getenv("MAIL_TO") or _DEFAULT_MAIL_ADDRESS).strip())
    mail_enabled: bool = field(default_factory=lambda: _env_bool("AGENTFORGE_MAIL_ENABLED", True))
    cors_origins_raw: str = field(
        default_factory=lambda: os.getenv(
            "AGENTFORGE_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        )
    )
    auto_seed: bool = field(default_factory=lambda: _env_bool("AGENTFORGE_AUTO_SEED", True))

    @property
    def db_path(self) -> Path:
        return self.data_dir / "agentforge.db"

    @property
    def artifacts_dir(self) -> Path:
        return self.data_dir / "artifacts"

    @property
    def cors_origins(self) -> list[str]:
        return [item.strip() for item in self.cors_origins_raw.split(",") if item.strip()]

    @property
    def smtp_use_ssl(self) -> bool:
        """Port 465 uses implicit TLS; other ports use STARTTLS."""
        return self.smtp_port == 465

    @property
    def smtp_configured(self) -> bool:
        return bool(self.mail_enabled and self.smtp_user and "".join(self.smtp_password.split()))

    @property
    def outbox_dir(self) -> Path:
        return self.data_dir / "outbox"

    @property
    def llm_live(self) -> bool:
        """Live calls only happen when explicitly enabled and a key exists."""
        return self.llm_mode == "live" and bool(self.openai_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    load_env_file(ROOT / ".env")
    return Settings()
