from __future__ import annotations
from typing import List, Dict, Any

def build_description(summary: str, acceptance_criteria: List[str]) -> Dict[str, Any]:
    """Build a minimal Atlassian Document Format (ADF) description."""
    content = []
    if summary:
        content.append({
            "type": "paragraph",
            "content": [{"type": "text", "text": summary}]
        })
    if acceptance_criteria:
        items = []
        for ac in acceptance_criteria:
            items.append({
                "type": "listItem",
                "content": [
                    {"type": "paragraph", "content": [{"type": "text", "text": ac}]}
                ]
            })
        content.append({"type": "bulletList", "content": items})
    return {"type": "doc", "version": 1, "content": content}
