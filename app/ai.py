from __future__ import annotations
import json, re, requests
from typing import List
from pydantic import ValidationError
from .settings import get_settings
from .models import ParsedTicket

PROMPT_TEMPLATE = """
You are an expert Jira ticket planner and senior software architect.
Read the following requirement and generate the appropriate Jira ticket(s).

Rules:
- Return ONLY a JSON object with this structure:
  {{
    "tickets": [
      {{
        "title": "...",
        "type": "Story" | "Task" | "Bug" | "Epic",
        "priority": "Highest" | "High" | "Medium" | "Low" | "Lowest",
        "labels": ["tag1", "tag2"],
        "components": ["component1"],
        "summary": "one sentence summary",
        "acceptanceCriteria": ["criteria1", "criteria2"],
        "epic_title": null
      }}
    ]
  }}

- If only one ticket is needed, return just one.
- Do NOT add markdown, comments, or explanations. please add example code snippets with good and bad examples.
- Input text:
---
{TEXT}
---
"""

def _extract_json(text: str):
    """Extract valid JSON from messy model output."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"Model did not return JSON:\n{text[:400]}")
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}\n{text[:400]}")

def extract_tickets(text: str, n: int, project_key: str) -> List[ParsedTicket]:
    s = get_settings()
    prompt = PROMPT_TEMPLATE.format(TEXT=text)

    # --- Local Ollama model path ---
    if s.ai_provider == "local":
        payload = {
            "model": s.local_model_name,
            "prompt": prompt,
            "options": {"num_predict": 2048},
            "stream": False
        }
        try:
            resp = requests.post(s.local_model_api, json=payload)
            resp.raise_for_status()
            content = resp.json().get("response", "")
        except Exception as e:
            raise ValueError(f"Local model request failed: {e}")

    # --- OpenAI fallback path ---
    else:
        from openai import OpenAI
        client = OpenAI(api_key=s.openai_api_key)
        completion = client.chat.completions.create(
            model=s.openai_model,
            temperature=0,
            messages=[
                {"role": "system", "content": "Return valid JSON only."},
                {"role": "user", "content": prompt},
            ]
        )
        content = completion.choices[0].message.content

    # --- Parse model output ---
    data = _extract_json(content)
    if not isinstance(data, dict) or "tickets" not in data:
        raise ValueError("Expected an object with key 'tickets'.")

    out = []
    errors = []
    for idx, item in enumerate(data["tickets"]):
        try:
            out.append(ParsedTicket(**item))
        except ValidationError as ve:
            errors.append(f"Item {idx} invalid: {ve}")

    if errors:
        raise ValueError("; ".join(errors))
    return out
