from __future__ import annotations
from typing import Dict, List
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from .settings import get_settings
from .models import ParseRequest, ParseResponse, CreateRequest, CreateResponse, CreatedItem, ParsedTicket
from .ai import extract_tickets
from .jira import JiraClient, build_issue_fields
from .adf import build_description

s = get_settings()
app = FastAPI(title="Jira AutoTicket Creator")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/parse", response_model=ParseResponse)
def api_parse(req: ParseRequest):
    try:
        project_key = (req.project_key or s.jira_project_key or "").strip().upper()
        tickets = extract_tickets(req.text, 0, project_key)
        return ParseResponse(tickets=tickets)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/create", response_model=CreateResponse)
def api_create(req: CreateRequest):
    jc = JiraClient(s.jira_base_url, s.jira_email, s.jira_api_token)
    project_key = (req.project_key or s.jira_project_key or "").strip().upper()

    # Load fields to detect Epic Name / Epic Link
    fields = jc.get_all_fields()
    epic_name_field_id = None
    epic_link_field_id = None
    for f in fields:
        name = (f.get("name") or "").lower()
        fid = f.get("id")
        if "epic name" in name:
            epic_name_field_id = fid
        if "epic link" in name:
            epic_link_field_id = fid

    epics: List[ParsedTicket] = [t for t in req.tickets if t.type == "Epic"]
    others: List[ParsedTicket] = [t for t in req.tickets if t.type != "Epic"]

    results: List[CreatedItem] = []
    created_epic_keys_by_title: Dict[str, str] = {}

    # Create Epics first
    for t in epics:
        try:
            if req.dedupe:
                dups = jc.search_duplicates(project_key, t.title)
                if dups:
                    results.append(CreatedItem(requested=t, skippedReason=f"duplicate (e.g., {dups[0]})"))
                    continue
            extra = {}
            warning = None
            if epic_name_field_id:
                extra[epic_name_field_id] = t.title
            else:
                warning = "Epic Name field not found; creating Epic without Epic Name."
            fields_payload = build_issue_fields(
                project_key, t.title, t.type, t.priority, t.labels, t.components,
                build_description(t.summary or "", t.acceptanceCriteria or []),
                extra=extra
            )
            created = jc.create_issue(fields_payload)
            key = created.get("key")
            url = f"{s.jira_base_url}/browse/{key}" if key else None
            if t.epic_title and key:
                created_epic_keys_by_title[t.epic_title] = key
            results.append(CreatedItem(requested=t, createdKey=key, url=url, warning=warning))
        except Exception as e:
            results.append(CreatedItem(requested=t, skippedReason=f"error: {e}"))

    # Non-epics (batch)
    batch_fields: List[dict] = []
    batch_map: List[ParsedTicket] = []

    def flush_batch():
        nonlocal batch_fields, batch_map, results
        if not batch_fields:
            return
        ok, res = jc.bulk_create(batch_fields)
        if ok:
            for idx, created in enumerate(res):
                t = batch_map[idx]
                key = created.get("key")
                url = f"{s.jira_base_url}/browse/{key}" if key else None
                results.append(CreatedItem(requested=t, createdKey=key, url=url))
        else:
            for t, fields_payload in zip(batch_map, batch_fields):
                try:
                    created = jc.create_issue(fields_payload)
                    key = created.get("key")
                    url = f"{s.jira_base_url}/browse/{key}" if key else None
                    results.append(CreatedItem(requested=t, createdKey=key, url=url))
                except Exception as e:
                    results.append(CreatedItem(requested=t, skippedReason=f"error: {e}"))
        batch_fields.clear()
        batch_map.clear()

    for t in others:
        try:
            if req.dedupe:
                dups = jc.search_duplicates(project_key, t.title)
                if dups:
                    results.append(CreatedItem(requested=t, skippedReason=f"duplicate (e.g., {dups[0]})"))
                    continue
            extra = {}
            if t.epic_title and epic_link_field_id and (t.epic_title in created_epic_keys_by_title):
                extra[epic_link_field_id] = created_epic_keys_by_title[t.epic_title]
            fields_payload = build_issue_fields(
                project_key, t.title, t.type, t.priority, t.labels, t.components,
                build_description(t.summary or "", t.acceptanceCriteria or []),
                extra=extra if extra else None
            )
            batch_fields.append(fields_payload)
            batch_map.append(t)
            if len(batch_fields) >= 40:
                flush_batch()
        except Exception as e:
            results.append(CreatedItem(requested=t, skippedReason=f"error: {e}"))

    flush_batch()
    return CreateResponse(results=results)

# Serve static UI at /ui
app.mount("/ui", StaticFiles(directory="public", html=True), name="static")
from fastapi.responses import RedirectResponse

@app.get("/")
def root():
    return RedirectResponse(url="/ui")
