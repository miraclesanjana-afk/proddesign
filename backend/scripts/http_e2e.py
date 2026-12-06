"""HTTP end-to-end check against a running server.

    .venv\\Scripts\\python backend\\scripts\\http_e2e.py [base_url]

Starts a run on the first project, accepts both human gates and verifies the
artifact, preview, command and UI endpoints. It leaves the completed run in the
database so the frontend has something to show.
"""

from __future__ import annotations

import sys
import time

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"


def wait_health() -> dict:
    last_error = ""
    for _ in range(60):
        try:
            response = httpx.get(f"{BASE}/api/health", timeout=2)
            if response.status_code == 200:
                return response.json()
            last_error = f"HTTP {response.status_code}"
        except Exception as exc:  # noqa: BLE001
            last_error = str(exc)
        time.sleep(0.25)
    raise SystemExit(f"Server not reachable at {BASE}: {last_error}")


def poll_run(run_id: str, predicate, timeout: float = 40.0) -> dict:
    detail: dict = {}
    deadline = time.time() + timeout
    while time.time() < deadline:
        response = httpx.get(f"{BASE}/api/runs/{run_id}", timeout=5)
        response.raise_for_status()
        detail = response.json()
        if predicate(detail):
            return detail
        time.sleep(0.2)
    raise SystemExit(f"Timed out waiting for run condition. Last: {detail.get('status')} {detail.get('gate')}")


def main() -> None:
    print("health       ", wait_health())
    projects = httpx.get(f"{BASE}/api/projects", timeout=5).json()
    assert projects, "No projects seeded"
    project = projects[0]
    print("project      ", project["id"], project["name"], "| sources:", project["source_count"])

    run = httpx.post(f"{BASE}/api/projects/{project['id']}/runs", timeout=10).json()
    run_id = run["id"]
    print("run started  ", run_id)

    detail = poll_run(run_id, lambda item: item["status"] == "awaiting_decision")
    assert detail["gate"]["id"] == "gate_proposal", detail["gate"]
    chosen = next(option["id"] for option in detail["gate"]["options"] if option.get("recommended"))
    httpx.post(
        f"{BASE}/api/runs/{run_id}/decision",
        json={"gate": "gate_proposal", "action": "accept", "proposal_id": chosen, "note": "HTTP e2e"},
        timeout=10,
    ).raise_for_status()
    print("proposal     ", chosen, "accepted")

    detail = poll_run(run_id, lambda item: item["status"] == "awaiting_decision")
    assert detail["gate"]["id"] == "gate_demo", detail["gate"]
    httpx.post(
        f"{BASE}/api/runs/{run_id}/decision",
        json={"gate": "gate_demo", "action": "accept", "note": "HTTP e2e"},
        timeout=10,
    ).raise_for_status()

    detail = poll_run(run_id, lambda item: item["status"] == "completed")
    validation = detail["validation"]
    print(
        "completed    ",
        f"artifacts={len(detail['artifacts'])}",
        f"validation={validation['passed']}/{validation['total']}",
        f"cost=${detail['metrics']['cost_usd']:.5f}",
    )
    assert validation["passed"] == validation["total"], validation

    reply = httpx.post(
        f"{BASE}/api/runs/{run_id}/commands", json={"text": "summarize the decision"}, timeout=10
    ).json()
    print("command      ", reply["reply"])

    preview = httpx.get(f"{BASE}/api/runs/{run_id}/preview", timeout=10)
    print("preview      ", preview.status_code, preview.headers.get("content-type"), len(preview.text))
    assert preview.status_code == 200 and "<!doctype html>" in preview.text.lower()

    summary = httpx.get(f"{BASE}/api/runs/{run_id}/artifacts/summary.md", timeout=10)
    print("summary.md   ", summary.status_code, len(summary.text))
    assert summary.status_code == 200

    with httpx.stream("GET", f"{BASE}/api/runs/{run_id}/events?after=0", timeout=5) as response:
        print("sse          ", response.status_code, response.headers.get("content-type"))
        first = next(response.iter_lines())
        assert first.startswith("id: "), first

    ui = httpx.get(f"{BASE}/", timeout=10)
    print("ui           ", ui.status_code, len(ui.text), 'id="root"' in ui.text)
    assert ui.status_code == 200

    print("PASS")
    print("RUN_ID", run_id)


if __name__ == "__main__":
    main()
