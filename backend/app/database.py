"""SQLite persistence for projects, runs, events, artifacts and human decisions."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    brief_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    label TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    status TEXT NOT NULL,
    stage TEXT NOT NULL,
    progress REAL NOT NULL DEFAULT 0,
    state_json TEXT NOT NULL,
    tokens_in INTEGER NOT NULL DEFAULT 0,
    tokens_out INTEGER NOT NULL DEFAULT 0,
    cost_usd REAL NOT NULL DEFAULT 0,
    error TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    seq INTEGER NOT NULL,
    type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(run_id, seq)
);
CREATE TABLE IF NOT EXISTS artifacts (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    kind TEXT NOT NULL,
    path TEXT NOT NULL,
    meta_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    UNIQUE(run_id, name)
);
CREATE TABLE IF NOT EXISTS decisions (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    gate TEXT NOT NULL,
    action TEXT NOT NULL,
    proposal_id TEXT,
    note TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_run ON events(run_id, seq);
CREATE INDEX IF NOT EXISTS idx_runs_project ON runs(project_id, created_at);
CREATE INDEX IF NOT EXISTS idx_sources_project ON sources(project_id);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        with self._cursor() as cur:
            cur.executescript(SCHEMA)

    @contextmanager
    def _cursor(self) -> Iterator[sqlite3.Cursor]:
        with self._lock:
            conn = sqlite3.connect(self.path, check_same_thread=False, timeout=30)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA foreign_keys=ON")
            try:
                cur = conn.cursor()
                yield cur
                conn.commit()
            finally:
                conn.close()

    # ---------------------------------------------------------------- projects
    def create_project(self, name: str, brief: dict[str, Any]) -> dict[str, Any]:
        project = {
            "id": f"prj_{uuid.uuid4().hex[:12]}",
            "name": name,
            "brief": brief,
            "created_at": now_iso(),
        }
        with self._cursor() as cur:
            cur.execute(
                "INSERT INTO projects(id, name, brief_json, created_at) VALUES(?,?,?,?)",
                (project["id"], name, json.dumps(brief, ensure_ascii=False), project["created_at"]),
            )
        return project

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        with self._cursor() as cur:
            row = cur.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "name": row["name"],
            "brief": json.loads(row["brief_json"]),
            "created_at": row["created_at"],
        }

    def list_projects(self) -> list[dict[str, Any]]:
        with self._cursor() as cur:
            rows = cur.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
        return [
            {
                "id": row["id"],
                "name": row["name"],
                "brief": json.loads(row["brief_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def count_projects(self) -> int:
        with self._cursor() as cur:
            return int(cur.execute("SELECT COUNT(*) FROM projects").fetchone()[0])

    # ----------------------------------------------------------------- sources
    def add_source(self, project_id: str, kind: str, label: str, content: str) -> dict[str, Any]:
        source = {
            "id": f"src_{uuid.uuid4().hex[:12]}",
            "project_id": project_id,
            "kind": kind,
            "label": label,
            "content": content,
            "created_at": now_iso(),
        }
        with self._cursor() as cur:
            cur.execute(
                "INSERT INTO sources(id, project_id, kind, label, content, created_at) VALUES(?,?,?,?,?,?)",
                (
                    source["id"],
                    project_id,
                    kind,
                    label,
                    content,
                    source["created_at"],
                ),
            )
        return source

    def list_sources(self, project_id: str) -> list[dict[str, Any]]:
        with self._cursor() as cur:
            rows = cur.execute(
                "SELECT * FROM sources WHERE project_id=? ORDER BY created_at ASC", (project_id,)
            ).fetchall()
        return [dict(row) for row in rows]

    # -------------------------------------------------------------------- runs
    def create_run(self, project_id: str, state: dict[str, Any]) -> dict[str, Any]:
        stamp = now_iso()
        run = {
            "id": f"run_{uuid.uuid4().hex[:12]}",
            "project_id": project_id,
            "status": "queued",
            "stage": "queued",
            "progress": 0.0,
            "state": state,
            "tokens_in": 0,
            "tokens_out": 0,
            "cost_usd": 0.0,
            "error": None,
            "created_at": stamp,
            "updated_at": stamp,
        }
        with self._cursor() as cur:
            cur.execute(
                """INSERT INTO runs(id, project_id, status, stage, progress, state_json,
                   tokens_in, tokens_out, cost_usd, created_at, updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    run["id"],
                    project_id,
                    run["status"],
                    run["stage"],
                    run["progress"],
                    json.dumps(state, ensure_ascii=False),
                    run["tokens_in"],
                    run["tokens_out"],
                    run["cost_usd"],
                    run["created_at"],
                    run["updated_at"],
                ),
            )
        return run

    def _row_to_run(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "project_id": row["project_id"],
            "status": row["status"],
            "stage": row["stage"],
            "progress": row["progress"],
            "state": json.loads(row["state_json"]),
            "tokens_in": row["tokens_in"],
            "tokens_out": row["tokens_out"],
            "cost_usd": row["cost_usd"],
            "error": row["error"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self._cursor() as cur:
            row = cur.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        return self._row_to_run(row) if row else None

    def update_run(
        self,
        run_id: str,
        *,
        state: dict[str, Any] | None = None,
        status: str | None = None,
        stage: str | None = None,
        progress: float | None = None,
        tokens_in: int | None = None,
        tokens_out: int | None = None,
        cost_usd: float | None = None,
        error: str | None = None,
    ) -> None:
        fields: dict[str, Any] = {"updated_at": now_iso()}
        if state is not None:
            fields["state_json"] = json.dumps(state, ensure_ascii=False)
        for key, value in {
            "status": status,
            "stage": stage,
            "progress": progress,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "cost_usd": cost_usd,
            "error": error,
        }.items():
            if value is not None:
                fields[key] = value
        assignments = ", ".join(f"{key}=?" for key in fields)
        with self._cursor() as cur:
            cur.execute(
                f"UPDATE runs SET {assignments} WHERE id=?",
                (*fields.values(), run_id),
            )

    def list_runs(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with self._cursor() as cur:
            if project_id:
                rows = cur.execute(
                    "SELECT * FROM runs WHERE project_id=? ORDER BY created_at DESC", (project_id,)
                ).fetchall()
            else:
                rows = cur.execute("SELECT * FROM runs ORDER BY created_at DESC").fetchall()
        return [self._row_to_run(row) for row in rows]

    def latest_run(self, project_id: str) -> dict[str, Any] | None:
        runs = self.list_runs(project_id)
        return runs[0] if runs else None

    # ------------------------------------------------------------------ events
    def add_event(self, run_id: str, event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        stamp = now_iso()
        with self._cursor() as cur:
            row = cur.execute(
                "SELECT COALESCE(MAX(seq),0) FROM events WHERE run_id=?", (run_id,)
            ).fetchone()
            seq = int(row[0]) + 1
            cur.execute(
                "INSERT INTO events(run_id, seq, type, payload_json, created_at) VALUES(?,?,?,?,?)",
                (run_id, seq, event_type, json.dumps(payload, ensure_ascii=False), stamp),
            )
        return {
            "run_id": run_id,
            "seq": seq,
            "type": event_type,
            "payload": payload,
            "created_at": stamp,
        }

    def list_events(self, run_id: str, after: int = 0, limit: int = 2000) -> list[dict[str, Any]]:
        with self._cursor() as cur:
            rows = cur.execute(
                "SELECT * FROM events WHERE run_id=? AND seq>? ORDER BY seq ASC LIMIT ?",
                (run_id, after, limit),
            ).fetchall()
        return [
            {
                "run_id": row["run_id"],
                "seq": row["seq"],
                "type": row["type"],
                "payload": json.loads(row["payload_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    # --------------------------------------------------------------- artifacts
    def upsert_artifact(
        self, run_id: str, name: str, kind: str, path: str, meta: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        stamp = now_iso()
        artifact_id = f"art_{uuid.uuid4().hex[:12]}"
        with self._cursor() as cur:
            cur.execute(
                """INSERT INTO artifacts(id, run_id, name, kind, path, meta_json, created_at)
                   VALUES(?,?,?,?,?,?,?)
                   ON CONFLICT(run_id, name) DO UPDATE SET
                     kind=excluded.kind, path=excluded.path, meta_json=excluded.meta_json""",
                (
                    artifact_id,
                    run_id,
                    name,
                    kind,
                    path,
                    json.dumps(meta or {}, ensure_ascii=False),
                    stamp,
                ),
            )
        return {"run_id": run_id, "name": name, "kind": kind, "path": path, "meta": meta or {}}

    def list_artifacts(self, run_id: str) -> list[dict[str, Any]]:
        with self._cursor() as cur:
            rows = cur.execute(
                "SELECT * FROM artifacts WHERE run_id=? ORDER BY name ASC", (run_id,)
            ).fetchall()
        return [
            {
                "name": row["name"],
                "kind": row["kind"],
                "path": row["path"],
                "meta": json.loads(row["meta_json"]),
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    # --------------------------------------------------------------- decisions
    def add_decision(
        self,
        run_id: str,
        gate: str,
        action: str,
        proposal_id: str | None = None,
        note: str = "",
    ) -> dict[str, Any]:
        decision = {
            "id": f"dec_{uuid.uuid4().hex[:12]}",
            "run_id": run_id,
            "gate": gate,
            "action": action,
            "proposal_id": proposal_id,
            "note": note,
            "created_at": now_iso(),
        }
        with self._cursor() as cur:
            cur.execute(
                """INSERT INTO decisions(id, run_id, gate, action, proposal_id, note, created_at)
                   VALUES(?,?,?,?,?,?,?)""",
                (
                    decision["id"],
                    run_id,
                    gate,
                    action,
                    proposal_id,
                    note,
                    decision["created_at"],
                ),
            )
        return decision
