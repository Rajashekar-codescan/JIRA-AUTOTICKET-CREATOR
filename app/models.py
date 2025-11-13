from __future__ import annotations
from typing import List, Optional
from pydantic import BaseModel

class ParsedTicket(BaseModel):
    title: str
    type: str = "Story"  # Story | Task | Bug | Epic | Improvement
    priority: Optional[str] = "Medium"  # Highest|High|Medium|Low|Lowest
    labels: Optional[List[str]] = []
    components: Optional[List[str]] = []
    summary: Optional[str] = ""
    acceptanceCriteria: Optional[List[str]] = []
    epic_title: Optional[str] = None

class ParseRequest(BaseModel):
    text: str
    project_key: Optional[str] = None
    version: Optional[int] = 0   # for alternate generations

class ParseResponse(BaseModel):
    tickets: List[ParsedTicket]

class CreateRequest(BaseModel):
    tickets: List[ParsedTicket]
    project_key: Optional[str] = None
    dedupe: bool = True

class CreatedItem(BaseModel):
    requested: ParsedTicket
    createdKey: Optional[str] = None
    url: Optional[str] = None
    skippedReason: Optional[str] = None
    warning: Optional[str] = None

class CreateResponse(BaseModel):
    results: List[CreatedItem]
