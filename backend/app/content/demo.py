"""Generates a short, runnable demo of the accepted proposal's workflow."""

from __future__ import annotations

import html as html_module
import json
from typing import Any

from ..domain import ProductContext


def _esc_js(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def _initials(name: str) -> str:
    return "".join(part[0] for part in name.split()[:2]).upper()


DEMO_CSS = """
:root { color-scheme: dark; }
* { box-sizing: border-box; }
body {
  margin: 0; background:
    radial-gradient(1100px 500px at 85% -10%, rgba(56,189,248,.10), transparent 60%),
    #0b1220;
  color: #e8eef7; font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  -webkit-font-smoothing: antialiased;
}
.app { display: grid; grid-template-columns: 216px 1fr; min-height: 100vh; }
.sidebar {
  background: #0d1727; border-right: 1px solid #1e2f47; padding: 18px 12px;
  display: flex; flex-direction: column; gap: 4px;
}
.brand { display: flex; align-items: center; gap: 10px; padding: 4px 8px 18px; font-weight: 700; letter-spacing: -.02em; font-size: 14px; }
.logo {
  width: 30px; height: 30px; border-radius: 9px; flex: none;
  background: linear-gradient(135deg, #38bdf8, #6366f1);
  display: grid; place-items: center; color: #06111f; font-weight: 800; font-size: 13px;
}
.nav { display: flex; flex-direction: column; gap: 2px; }
.nav a {
  display: flex; align-items: center; gap: 10px; padding: 9px 10px; border-radius: 8px;
  color: #8fa3bd; text-decoration: none; font-size: 13px; transition: .15s;
}
.nav a:hover { background: #101d30; color: #e8eef7; }
.nav a.active { background: #13233a; color: #e8eef7; font-weight: 600; }
.nav .ico { width: 16px; text-align: center; opacity: .9; }
.sidebar-foot { margin-top: auto; padding: 11px; border: 1px solid #1e2f47; border-radius: 10px; font-size: 11px; color: #8fa3bd; line-height: 1.45; }
.sidebar-foot strong { color: #c8d6e8; display: block; margin-bottom: 2px; }
.main { min-width: 0; display: flex; flex-direction: column; }
.topbar {
  height: 58px; display: flex; align-items: center; gap: 14px; padding: 0 24px;
  border-bottom: 1px solid #1e2f47; background: rgba(11,18,32,.72);
  backdrop-filter: blur(8px); position: sticky; top: 0; z-index: 5;
}
.crumb { font-size: 13px; color: #8fa3bd; }
.crumb b { color: #dbe7f5; font-weight: 600; }
.grow { flex: 1; }
.avatar {
  width: 30px; height: 30px; border-radius: 50%; background: #1c3350; color: #9bd8ff;
  display: inline-grid; place-items: center; font-size: 11px; font-weight: 700; flex: none;
}
.avatar.sm { width: 24px; height: 24px; font-size: 9px; }
.content { padding: 24px; display: flex; flex-direction: column; gap: 18px; max-width: 1240px; width: 100%; margin: 0 auto; }
.page-head { display: flex; justify-content: space-between; align-items: flex-end; gap: 16px; flex-wrap: wrap; }
h1 { font-size: 24px; letter-spacing: -.03em; margin: 0 0 4px; }
.sub { color: #8fa3bd; font-size: 13px; margin: 0; }
.btn {
  border: 0; border-radius: 8px; padding: 9px 14px; font-size: 13px; font-weight: 650;
  cursor: pointer; background: #38bdf8; color: #06111f; font-family: inherit;
}
.btn:hover { filter: brightness(1.08); }
.btn-ghost { background: transparent; border: 1px solid #263a56; color: #c8d6e8; }
.btn-ghost:hover { background: #101d30; }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.kpi { background: linear-gradient(180deg, #111c2e, #0e1828); border: 1px solid #1e2f47; border-radius: 12px; padding: 14px; }
.kpi .label { font-size: 11px; text-transform: uppercase; letter-spacing: .08em; color: #8fa3bd; }
.kpi .value { font-size: 22px; font-weight: 700; margin-top: 6px; letter-spacing: -.02em; }
.kpi .delta { font-size: 11px; margin-top: 4px; color: #34d399; }
.kpi .delta.dim { color: #8fa3bd; }
.toolbar { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.chip {
  border: 1px solid #24374f; background: #0e1a2b; color: #9fb3ca; padding: 6px 11px;
  border-radius: 999px; font-size: 12px; cursor: pointer; font-family: inherit;
}
.chip:hover { border-color: #33506f; color: #dbe7f5; }
.chip.active { background: #132a44; border-color: #2f5b82; color: #cfe9ff; }
.count { font-size: 11px; color: #7f95b0; margin-left: 4px; }
.search {
  margin-left: auto; background: #0e1a2b; border: 1px solid #24374f; border-radius: 8px;
  padding: 7px 11px; color: #c8d6e8; font-size: 12px; width: 230px; outline: none; font-family: inherit;
}
.search:focus { border-color: #38bdf8; box-shadow: 0 0 0 3px rgba(56,189,248,.12); }
.table-card { background: #0e1828; border: 1px solid #1e2f47; border-radius: 12px; overflow: hidden; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
thead th {
  text-align: left; font-size: 11px; text-transform: uppercase; letter-spacing: .07em;
  color: #7f95b0; padding: 11px 14px; border-bottom: 1px solid #1e2f47; background: #101c2e;
  font-weight: 600; white-space: nowrap;
}
tbody td { padding: 11px 14px; border-bottom: 1px solid #16253b; color: #c8d6e8; }
tbody tr { cursor: pointer; transition: background .12s; }
tbody tr:hover { background: #12213a; }
tbody tr:last-child td { border-bottom: 0; }
.mono { font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 12px; color: #8fa3bd; }
.pill {
  display: inline-flex; align-items: center; gap: 6px; padding: 3px 9px; border-radius: 999px;
  font-size: 11px; font-weight: 600; border: 1px solid; white-space: nowrap;
}
.pill::before { content: ""; width: 5px; height: 5px; border-radius: 50%; background: currentColor; }
.pill-neutral { color: #9fb3ca; border-color: #2c405c; background: #132033; }
.pill-active { color: #7dd3fc; border-color: #1e4e6e; background: #0c2a3d; }
.pill-warn { color: #fbbf24; border-color: #5a4415; background: #2a210d; }
.pill-done { color: #34d399; border-color: #1d5140; background: #0c2a22; }
.person { display: flex; align-items: center; gap: 8px; white-space: nowrap; }
.prio { font-size: 12px; font-weight: 600; }
.prio-Urgent { color: #fb7185; } .prio-High { color: #fbbf24; }
.prio-Medium { color: #7dd3fc; } .prio-Low { color: #8fa3bd; }
.drawer {
  position: fixed; top: 0; right: 0; height: 100vh; width: 400px; background: #0d1829;
  border-left: 1px solid #1e2f47; transform: translateX(102%); transition: transform .25s ease;
  z-index: 20; display: flex; flex-direction: column; box-shadow: -20px 0 60px rgba(0,0,0,.35);
}
.drawer.open { transform: none; }
.drawer-head { padding: 18px 20px; border-bottom: 1px solid #1e2f47; display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; }
.drawer-head h2 { font-size: 16px; margin: 0 0 4px; letter-spacing: -.02em; }
.drawer-body { padding: 20px; overflow: auto; display: flex; flex-direction: column; gap: 16px; }
.drawer-foot { margin-top: auto; padding: 16px 20px; border-top: 1px solid #1e2f47; display: flex; gap: 8px; }
.field label { display: block; font-size: 11px; text-transform: uppercase; letter-spacing: .07em; color: #7f95b0; margin-bottom: 5px; }
.field select, .field input, .field textarea {
  width: 100%; background: #0b1626; border: 1px solid #24374f; border-radius: 7px;
  padding: 8px 10px; color: #dbe7f5; font-size: 13px; outline: none; font-family: inherit;
}
.field select:focus, .field input:focus { border-color: #38bdf8; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.meta-list { display: grid; gap: 9px; font-size: 12px; }
.meta-list div { display: flex; justify-content: space-between; gap: 10px; }
.meta-list span:first-child { color: #7f95b0; }
.timeline { display: flex; flex-direction: column; gap: 10px; font-size: 12px; color: #9fb3ca; border-top: 1px solid #1e2f47; padding-top: 14px; }
.tl { display: flex; gap: 10px; }
.tl .dot { width: 7px; height: 7px; border-radius: 50%; background: #38bdf8; margin-top: 5px; flex: none; }
.tl.dim .dot { background: #334155; }
.modal-back {
  position: fixed; inset: 0; background: rgba(4,9,17,.65); backdrop-filter: blur(4px);
  display: none; place-items: center; z-index: 30;
}
.modal-back.open { display: grid; }
.modal {
  width: 440px; max-width: calc(100vw - 32px); background: #0d1829; border: 1px solid #24374f;
  border-radius: 14px; padding: 20px; box-shadow: 0 30px 80px rgba(0,0,0,.5);
}
.modal h2 { margin: 0 0 4px; font-size: 17px; letter-spacing: -.02em; }
.modal .sub { margin-bottom: 16px; }
.form-grid { display: grid; gap: 12px; }
.modal-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }
.toast {
  position: fixed; bottom: 22px; left: 50%; transform: translate(-50%, 20px);
  background: #132a44; border: 1px solid #2f5b82; color: #cfe9ff; padding: 10px 16px;
  border-radius: 9px; font-size: 13px; opacity: 0; transition: .2s; pointer-events: none; z-index: 40;
}
.toast.show { opacity: 1; transform: translate(-50%, 0); }
@media (max-width: 900px) {
  .app { grid-template-columns: 1fr; }
  .sidebar { display: none; }
  .kpis { grid-template-columns: repeat(2, 1fr); }
  .drawer { width: 100vw; }
  .search { width: 100%; margin-left: 0; }
}
"""


DEMO_JS = r"""
const seedRecords = __RECORDS__;
const STATUSES = __STATUSES__;
const PEOPLE = __PEOPLE__;
const CUSTOMERS = __CUSTOMERS__;
let records = seedRecords.map((record) => ({ ...record }));
let activeFilter = "All";
let searchTerm = "";
let selectedId = null;

const el = (id) => document.getElementById(id);
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[char]));
const initials = (name) => name.split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
const isDone = (status) => /complete|closed|done|paid|resolved|delivered|won/i.test(status);
const pillClass = (status) => {
  const value = status.toLowerCase();
  if (/complete|closed|done|paid|resolved|delivered|won/.test(value)) return "pill-done";
  if (/blocked|hold|waiting|exception/.test(value)) return "pill-warn";
  if (/progress|site|transit|review|assigned|scheduled/.test(value)) return "pill-active";
  return "pill-neutral";
};

function filtered() {
  const query = searchTerm.toLowerCase();
  return records.filter((record) =>
    (activeFilter === "All" || record.status === activeFilter) &&
    (!query || `${record.title} ${record.customer} ${record.assignee} ${record.id}`.toLowerCase().includes(query))
  );
}

function renderKpis() {
  const open = records.filter((record) => !isDone(record.status)).length;
  const urgent = records.filter((record) => record.priority === "Urgent" || record.priority === "High").length;
  const done = records.filter((record) => isDone(record.status)).length;
  const value = records.reduce((sum, record) => sum + Number(record.value || 0), 0);
  el("kpi-open").textContent = open;
  el("kpi-urgent").textContent = urgent;
  el("kpi-done").textContent = done;
  el("kpi-value").textContent = "$" + value.toLocaleString();
}

function renderChips() {
  const options = ["All", ...STATUSES];
  el("chips").innerHTML = options.map((status) =>
    `<button class="chip ${status === activeFilter ? "active" : ""}" data-filter="${esc(status)}">${esc(status)}</button>`
  ).join("");
  el("chips").querySelectorAll("button").forEach((button) => {
    button.onclick = () => { activeFilter = button.dataset.filter; render(); };
  });
}

function renderTable() {
  const rows = filtered();
  el("rows").innerHTML = rows.length ? rows.map((record) => `
    <tr data-id="${esc(record.id)}">
      <td class="mono">${esc(record.id)}</td>
      <td>${esc(record.title)}</td>
      <td>${esc(record.customer)}</td>
      <td><div class="person"><span class="avatar sm">${esc(initials(record.assignee))}</span>${esc(record.assignee)}</div></td>
      <td class="prio prio-${esc(record.priority)}">${esc(record.priority)}</td>
      <td><span class="pill ${pillClass(record.status)}">${esc(record.status)}</span></td>
      <td class="mono">${esc(record.due)}</td>
    </tr>`).join("") : `<tr><td colspan="7" style="text-align:center;color:#7f95b0;padding:30px">No records match this view.</td></tr>`;
  el("rows").querySelectorAll("tr[data-id]").forEach((row) => {
    row.onclick = () => openDrawer(row.dataset.id);
  });
  el("result-count").textContent = `${rows.length} of ${records.length} records`;
}

function render() { renderChips(); renderTable(); renderKpis(); }

function openDrawer(id) {
  selectedId = id;
  const record = records.find((item) => item.id === id);
  if (!record) return;
  el("drawer-title").textContent = record.title;
  el("drawer-meta").innerHTML = `<span class="mono">${esc(record.id)}</span> · ${esc(record.customer)}`;
  el("d-customer").textContent = record.customer;
  el("d-assignee").textContent = record.assignee;
  el("d-priority").textContent = record.priority;
  el("d-due").textContent = record.due;
  el("d-value").textContent = "$" + Number(record.value).toLocaleString();
  el("d-desc").textContent = record.description;
  el("d-status").innerHTML = STATUSES.map((status) =>
    `<option ${status === record.status ? "selected" : ""}>${esc(status)}</option>`
  ).join("");
  el("drawer").classList.add("open");
}

function closeDrawer() { el("drawer").classList.remove("open"); selectedId = null; }

function saveStatus() {
  const record = records.find((item) => item.id === selectedId);
  if (!record) return;
  record.status = el("d-status").value;
  render(); openDrawer(selectedId);
  toast("Status updated to " + record.status);
}

function openModal() { el("modal-back").classList.add("open"); el("m-title").focus(); }
function closeModal() { el("modal-back").classList.remove("open"); }

function createRecord(event) {
  event.preventDefault();
  const title = el("m-title").value.trim();
  if (!title) return;
  const record = {
    id: "WO-" + (2100 + records.length),
    title,
    customer: el("m-customer").value,
    assignee: PEOPLE[records.length % PEOPLE.length],
    status: STATUSES[0],
    priority: el("m-priority").value,
    due: new Date(Date.now() + 5 * 864e5).toISOString().slice(0, 10),
    value: 950,
    description: "Created from the demo intake form.",
  };
  records = [record, ...records];
  el("m-title").value = "";
  closeModal(); render(); toast("Created " + record.id);
  setTimeout(() => openDrawer(record.id), 150);
}

let toastTimer;
function toast(message) {
  const node = el("toast");
  node.textContent = message;
  node.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => node.classList.remove("show"), 2400);
}

el("search").addEventListener("input", (event) => { searchTerm = event.target.value; renderTable(); });
el("drawer-close").onclick = closeDrawer;
el("drawer-save").onclick = saveStatus;
el("new-record").onclick = openModal;
el("modal-close").onclick = closeModal;
el("modal-back").addEventListener("click", (event) => { if (event.target === el("modal-back")) closeModal(); });
el("create-form").addEventListener("submit", createRecord);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") { closeDrawer(); closeModal(); }
});
render();
"""


HTML_SHELL = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>__TITLE__</title>
<style>__CSS__</style>
</head>
<body>
<div class="app">
  __BODY__
</div>
<div class="drawer" id="drawer" aria-label="Record detail">
  <div class="drawer-head">
    <div>
      <h2 id="drawer-title"></h2>
      <div class="sub" id="drawer-meta"></div>
    </div>
    <button class="btn btn-ghost" id="drawer-close">Close</button>
  </div>
  <div class="drawer-body">
    <div class="field">
      <label for="d-status">Status</label>
      <select id="d-status"></select>
    </div>
    <div class="meta-list">
      <div><span>Customer</span><span id="d-customer"></span></div>
      <div><span>Assignee</span><span id="d-assignee"></span></div>
      <div><span>Priority</span><span id="d-priority"></span></div>
      <div><span>Due</span><span id="d-due"></span></div>
      <div><span>Value</span><span id="d-value"></span></div>
    </div>
    <div class="field">
      <label>Description</label>
      <div class="sub" id="d-desc" style="line-height:1.55"></div>
    </div>
    <div class="timeline">
      <div class="tl"><span class="dot"></span><span>Record created from intake channel</span></div>
      <div class="tl"><span class="dot"></span><span>Triaged and assigned by the operations team</span></div>
      <div class="tl dim"><span class="dot"></span><span>Awaiting the next update…</span></div>
    </div>
  </div>
  <div class="drawer-foot">
    <button class="btn" id="drawer-save">Save status</button>
    <button class="btn btn-ghost" onclick="closeDrawer()">Cancel</button>
  </div>
</div>
<div class="modal-back" id="modal-back">
  <form class="modal" id="create-form">
    <h2>New __PRIMARY__</h2>
    <p class="sub">Capture the essentials now; enrich the record later.</p>
    <div class="form-grid">
      <div class="field">
        <label for="m-title">Title</label>
        <input id="m-title" required minlength="2" maxlength="200" placeholder="e.g. __EXAMPLE_TITLE__" />
      </div>
      <div class="grid2">
        <div class="field">
          <label for="m-customer">__CUSTOMER__</label>
          <select id="m-customer">__CUSTOMER_OPTIONS__</select>
        </div>
        <div class="field">
          <label for="m-priority">Priority</label>
          <select id="m-priority"><option>Low</option><option selected>Medium</option><option>High</option><option>Urgent</option></select>
        </div>
      </div>
    </div>
    <div class="modal-actions">
      <button type="button" class="btn btn-ghost" id="modal-close">Cancel</button>
      <button type="submit" class="btn">Create record</button>
    </div>
  </form>
</div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<script>__JS__</script>
</body>
</html>
"""


SERVER_TEMPLATE = '''"""Mock API for the generated demo.

Run:
    pip install fastapi uvicorn
    uvicorn server:app --reload --port 8001

The demo UI (index.html) runs standalone. This API mirrors the workflow's
contract for the handoff to engineering.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="__TITLE__ API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

STATUSES = __STATUSES__
RECORDS = __RECORDS__
NEXT_ID = 2200


class StatusUpdate(BaseModel):
    status: str
    note: str = ""


class RecordCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    customer: str
    priority: str = "Medium"
    assignee: str | None = None


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "service": "__TITLE__ demo", "time": datetime.now(timezone.utc).isoformat()}


@app.get("/api/records")
def list_records(status: str | None = None) -> list[dict]:
    if status:
        return [record for record in RECORDS if record["status"] == status]
    return RECORDS


@app.get("/api/records/{record_id}")
def get_record(record_id: str) -> dict:
    for record in RECORDS:
        if record["id"] == record_id:
            return record
    raise HTTPException(status_code=404, detail="Record not found")


@app.post("/api/records", status_code=201)
def create_record(payload: RecordCreate) -> dict:
    global NEXT_ID
    record = {
        "id": f"__ID_PREFIX__-{NEXT_ID}",
        "title": payload.title,
        "customer": payload.customer,
        "assignee": payload.assignee or "__DEFAULT_PERSON__",
        "status": STATUSES[0],
        "priority": payload.priority,
        "due": "2026-12-20",
        "value": 950,
        "description": "Created through the demo API.",
    }
    NEXT_ID += 1
    RECORDS.insert(0, record)
    return record


@app.patch("/api/records/{record_id}/status")
def update_status(record_id: str, payload: StatusUpdate) -> dict:
    if payload.status not in STATUSES:
        raise HTTPException(status_code=422, detail=f"Unknown status. Allowed: {STATUSES}")
    for record in RECORDS:
        if record["id"] == record_id:
            record["status"] = payload.status
            record["last_note"] = payload.note
            return record
    raise HTTPException(status_code=404, detail="Record not found")


@app.get("/api/analytics/summary")
def summary() -> dict:
    open_items = [record for record in RECORDS if record["status"] != STATUSES[-1]]
    return {
        "total": len(RECORDS),
        "open": len(open_items),
        "urgent": len([record for record in RECORDS if record["priority"] in {"Urgent", "High"}]),
        "queue_value": sum(record["value"] for record in RECORDS),
        "by_status": {status: len([r for r in RECORDS if r["status"] == status]) for status in STATUSES},
    }


@app.post("/api/knowledge/query")
def query_knowledge(payload: dict) -> dict:
    question = str(payload.get("question", "")).strip()
    if not question:
        raise HTTPException(status_code=422, detail="question is required")
    return {
        "answer": (
            "For a blocked record, confirm the external dependency, log the contact attempt, "
            "and escalate when the SLA timer passes 75%."
        ),
        "citations": [
            {"source": "SOP · Escalation policy", "section": "Blocked records", "updated_at": "2026-11-02"},
            {"source": "Historical resolutions", "section": "Top 5 similar cases", "updated_at": "2026-11-28"},
        ],
        "refused": False,
    }
'''


APP_JSX_TEMPLATE = r"""
// Generated React handoff sketch. Not wired into the demo HTML.
// Replace the mock API base with your environment, then split into components.
import { useEffect, useMemo, useState } from "react";

const API = "http://localhost:8001";
const STATUSES = __STATUSES__;

export default function __COMPONENT__() {
  const [records, setRecords] = useState([]);
  const [status, setStatus] = useState("All");
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState(null);

  async function load() {
    try {
      const response = await fetch(`${API}/api/records`);
      if (!response.ok) throw new Error(`API ${response.status}`);
      setRecords(await response.json());
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => { load(); }, []);

  const visible = useMemo(
    () => records.filter((record) =>
      (status === "All" || record.status === status) &&
      `${record.title} ${record.customer} ${record.id}`.toLowerCase().includes(query.toLowerCase())
    ),
    [records, status, query]
  );

  async function updateStatus(id, nextStatus) {
    const response = await fetch(`${API}/api/records/${id}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status: nextStatus, note: "Changed from the React client" }),
    });
    if (response.ok) {
      const updated = await response.json();
      setRecords((current) => current.map((record) => record.id === updated.id ? updated : record));
      setSelected(updated);
    }
  }

  return (
    <div className="min-h-screen bg-slate-950 p-6 text-slate-100">
      <header className="mb-6 flex items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">__PRIMARY_PLURAL__</h1>
          <p className="text-sm text-slate-400">__DOMAIN__ · mock API at {API}</p>
        </div>
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search records…"
          className="w-64 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm outline-none focus:border-sky-400"
        />
      </header>

      <div className="mb-4 flex flex-wrap gap-2">
        {["All", ...STATUSES].map((option) => (
          <button
            key={option}
            onClick={() => setStatus(option)}
            className={`rounded-full border px-3 py-1 text-xs ${
              status === option
                ? "border-sky-500 bg-sky-500/10 text-sky-300"
                : "border-slate-700 text-slate-400 hover:text-slate-200"
            }`}
          >
            {option}
          </button>
        ))}
      </div>

      {error && <p className="mb-4 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-300">{error}</p>}

      <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-950/60 text-xs uppercase tracking-wider text-slate-500">
            <tr>
              <th className="p-3">ID</th>
              <th className="p-3">__PRIMARY__</th>
              <th className="p-3">__CUSTOMER__</th>
              <th className="p-3">__SECONDARY__</th>
              <th className="p-3">Status</th>
              <th className="p-3">Priority</th>
            </tr>
          </thead>
          <tbody>
            {visible.map((record) => (
              <tr key={record.id} onClick={() => setSelected(record)} className="cursor-pointer border-t border-slate-800 hover:bg-slate-800/50">
                <td className="p-3 font-mono text-xs text-slate-400">{record.id}</td>
                <td className="p-3">{record.title}</td>
                <td className="p-3 text-slate-300">{record.customer}</td>
                <td className="p-3 text-slate-300">{record.assignee}</td>
                <td className="p-3">{record.status}</td>
                <td className="p-3 text-slate-300">{record.priority}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selected && (
        <aside className="fixed right-0 top-0 h-full w-96 overflow-auto border-l border-slate-800 bg-slate-900 p-5 shadow-2xl">
          <button onClick={() => setSelected(null)} className="mb-4 text-sm text-slate-400 hover:text-slate-200">Close</button>
          <h2 className="text-lg font-semibold">{selected.title}</h2>
          <p className="mb-4 font-mono text-xs text-slate-500">{selected.id} · {selected.customer}</p>
          <label className="mb-1 block text-xs uppercase tracking-wider text-slate-500">Status</label>
          <select
            value={selected.status}
            onChange={(event) => updateStatus(selected.id, event.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 p-2 text-sm"
          >
            {STATUSES.map((option) => <option key={option}>{option}</option>)}
          </select>
          <p className="mt-4 text-sm leading-relaxed text-slate-400">{selected.description}</p>
        </aside>
      )}
    </div>
  );
}
"""


def build_demo(
    ctx: ProductContext,
    proposal: dict[str, Any],
    estimate: dict[str, Any],
) -> dict[str, Any]:
    records = ctx.records
    statuses = ctx.statuses
    title = f"{ctx.project_name} · Operations Console"

    nav = [
        ("◫", "Overview", False),
        ("▤", ctx.primary_plural, True),
        ("◉", ctx.secondary_plural, False),
        ("✧", "Knowledge", False),
        ("⚙", "Settings", False),
    ]
    nav_html = "\n".join(
        f'<a href="#" class="{"active" if active else ""}"><span class="ico">{icon}</span>{html_module.escape(label)}</a>'
        for icon, label, active in nav
    )
    body = f"""
  <aside class="sidebar">
    <div class="brand"><span class="logo">◈</span>{html_module.escape(ctx.project_name)}</div>
    <nav class="nav">
      {nav_html}
    </nav>
    <div class="sidebar-foot">
      <strong>Demo build · v0.1</strong>
      Generated from the <em>{html_module.escape(proposal['name'])}</em> proposal.
    </div>
  </aside>
  <main class="main">
    <header class="topbar">
      <div class="crumb"><b>{html_module.escape(ctx.project_name)}</b> / {html_module.escape(ctx.primary_plural)}</div>
      <div class="grow"></div>
      <div class="avatar">{html_module.escape(_initials(ctx.people[0]))}</div>
    </header>
    <section class="content">
      <div class="page-head">
        <div>
          <h1>{html_module.escape(ctx.primary_plural)}</h1>
          <p class="sub">{html_module.escape(ctx.domain.title())} · tracking {html_module.escape(ctx.kpis[0].lower())}, {html_module.escape(ctx.kpis[1].lower())} and more.</p>
        </div>
        <button class="btn" id="new-record">+ New {html_module.escape(ctx.primary.lower())}</button>
      </div>
      <div class="kpis">
        <div class="kpi"><div class="label">Open {html_module.escape(ctx.primary_plural)}</div><div class="value" id="kpi-open">0</div><div class="delta">live queue</div></div>
        <div class="kpi"><div class="label">High priority</div><div class="value" id="kpi-urgent">0</div><div class="delta" style="color:#fbbf24">needs attention</div></div>
        <div class="kpi"><div class="label">Completed</div><div class="value" id="kpi-done">0</div><div class="delta">this period</div></div>
        <div class="kpi"><div class="label">Queue value</div><div class="value" id="kpi-value">$0</div><div class="delta dim">across all records</div></div>
      </div>
      <div class="toolbar">
        <div id="chips" style="display:flex;gap:8px;flex-wrap:wrap"></div>
        <span class="count" id="result-count"></span>
        <input class="search" id="search" placeholder="Search records, customers, people…" />
      </div>
      <div class="table-card">
        <table>
          <thead>
            <tr>
              <th>ID</th><th>{html_module.escape(ctx.primary)}</th><th>{html_module.escape(ctx.customer)}</th>
              <th>{html_module.escape(ctx.secondary)}</th><th>Priority</th><th>Status</th><th>Due</th>
            </tr>
          </thead>
          <tbody id="rows"></tbody>
        </table>
      </div>
    </section>
  </main>"""

    demo_js = (
        DEMO_JS.replace("__RECORDS__", _esc_js(records))
        .replace("__STATUSES__", _esc_js(statuses))
        .replace("__PEOPLE__", _esc_js(ctx.people))
        .replace("__CUSTOMERS__", _esc_js(ctx.companies))
    )
    customer_options = "".join(
        f"<option>{html_module.escape(company)}</option>" for company in ctx.companies
    )
    demo_html = (
        HTML_SHELL.replace("__TITLE__", html_module.escape(title))
        .replace("__CSS__", DEMO_CSS)
        .replace("__BODY__", body)
        .replace("__JS__", demo_js)
        .replace("__PRIMARY__", html_module.escape(ctx.primary))
        .replace("__CUSTOMER__", html_module.escape(ctx.customer))
        .replace("__CUSTOMER_OPTIONS__", customer_options)
        .replace("__EXAMPLE_TITLE__", html_module.escape(ctx.record_titles[0]))
    )

    server_py = (
        SERVER_TEMPLATE.replace("__TITLE__", ctx.project_name)
        .replace("__STATUSES__", json.dumps(statuses, indent=4))
        .replace("__RECORDS__", json.dumps(records, indent=4))
        .replace("__ID_PREFIX__", ctx.primary[:2].upper())
        .replace("__DEFAULT_PERSON__", ctx.people[0])
    )

    component_name = "".join(part for part in ctx.primary.split()) + "Console"
    app_jsx = (
        APP_JSX_TEMPLATE.replace("__STATUSES__", json.dumps(statuses, indent=2))
        .replace("__COMPONENT__", component_name)
        .replace("__PRIMARY__", ctx.primary)
        .replace("__PRIMARY_PLURAL__", ctx.primary_plural)
        .replace("__CUSTOMER__", ctx.customer)
        .replace("__SECONDARY__", ctx.secondary)
        .replace("__DOMAIN__", ctx.domain.title())
    )

    walkthrough = f"""# Demo walkthrough · {ctx.project_name}

**Length:** ~75 seconds · **Proposal:** {proposal['name']}

| Time | Action | What to say |
|---|---|---|
| 0:00–0:10 | Open `index.html` | "This is the {ctx.domain} console generated from the accepted proposal: {proposal['name']}." |
| 0:10–0:22 | Point at KPI strip and table | "The daily queue is one screen: open work, high-priority items, completions and queue value." |
| 0:22–0:34 | Type in search, click a status chip | "Filtering and search are instant; status chips map to the workflow states in the spec." |
| 0:34–0:48 | Click a row, change status, save | "Opening a record shows customer context, assignment and the audit-friendly status change." |
| 0:48–1:02 | Click **New {ctx.primary.lower()}**, fill and create | "Intake is two fields and a customer lookup; duplicates and enrichment happen server-side." |
| 1:02–1:10 | Show the toast + updated table | "Every action is optimistic in the UI and confirmed by the API." |
| 1:10–1:15 | Close | "The mock API in `server.py` mirrors the OpenAPI contract for the engineering handoff." |

## What is real vs mocked

- **Real:** interaction model, status model, table, drawer, intake, filtering, KPI calculations.
- **Mocked:** persistence (in-memory), authentication, external integrations, notifications.
- The FastAPI mock in `server.py` exposes list/detail/create/status/summary/knowledge endpoints.
"""

    readme = f"""# {ctx.project_name} · Demo bundle

Generated by AgentForge for the **{proposal['name']}** proposal.

## Files

- `index.html` – self-contained interactive console (no build step, no CDN).
- `server.py` – FastAPI mock of the core API contract.
- `App.jsx` – React handoff sketch for the real frontend.
- `seed.json` – sample records used by the demo.
- `walkthrough.md` – 75-second demo script.

## Run the UI

Open `index.html` in a browser. That is it.

## Run the mock API

```bash
pip install fastapi uvicorn
uvicorn server:app --reload --port 8001
```

Docs: http://localhost:8001/docs

## Scope

Estimated build for this proposal: **{estimate['timeline_weeks']} weeks**, {estimate['team_size']} people,
{estimate['cost_low']:,}–{estimate['cost_high']:,} USD (planning-grade).
"""

    return {
        "summary": (
            f"Interactive {ctx.domain} console with a seeded queue, detail drawer, intake form, "
            f"filters and a FastAPI mock API."
        ),
        "files": {
            "demo/index.html": demo_html,
            "demo/server.py": server_py,
            "demo/App.jsx": app_jsx,
            "demo/seed.json": json.dumps(records, indent=2),
            "demo/walkthrough.md": walkthrough,
            "demo/README.md": readme,
        },
        "preview": "demo/index.html",
    }
