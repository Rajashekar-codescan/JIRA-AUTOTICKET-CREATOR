from __future__ import annotations
import requests
from typing import Any, Dict, List, Optional, Tuple
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

HEADERS_JSON = {
    "Accept": "application/json",
    "Content-Type": "application/json"
}

class JiraError(RuntimeError):
    pass

class JiraClient:
    def __init__(self, base_url: str, email: str, token: str):
        self.base = base_url.rstrip("/")
        self.auth = (email, token)

    def _url(self, path: str) -> str:
        return f"{self.base}{path}"

    def _check(self, r: requests.Response) -> Any:
        if r.status_code >= 400:
            try:
                detail = r.json()
            except Exception:
                detail = r.text
            raise JiraError(f"Jira API {r.status_code}: {detail}")
        if r.headers.get("Content-Type", "").startswith("application/json"):
            return r.json()
        return r.text

    @retry(reraise=True, stop=stop_after_attempt(4),
           wait=wait_exponential(multiplier=1, min=1, max=8),
           retry=retry_if_exception_type(JiraError))
    def get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        r = requests.get(self._url(path), params=params, headers={"Accept": "application/json"}, auth=self.auth)
        return self._check(r)

    @retry(reraise=True, stop=stop_after_attempt(4),
           wait=wait_exponential(multiplier=1, min=1, max=8),
           retry=retry_if_exception_type(JiraError))
    def post(self, path: str, json_body: Dict[str, Any]) -> Any:
        r = requests.post(self._url(path), headers=HEADERS_JSON, json=json_body, auth=self.auth)
        return self._check(r)

    # ---- Helpers ----
    def get_all_fields(self) -> List[Dict[str, Any]]:
        return self.get("/rest/api/3/field")

    def create_issue(self, fields: Dict[str, Any]) -> Dict[str, Any]:
        return self.post("/rest/api/3/issue", {"fields": fields})

    def bulk_create(self, issue_fields_list: List[Dict[str, Any]]) -> Tuple[bool, List[Dict[str, Any]]]:
        try:
            res = self.post("/rest/api/3/issue/bulk", {"issueUpdates": [{"fields": f} for f in issue_fields_list]})
            return True, res.get("issues", [])
        except JiraError as e:
            return False, [{"error": str(e)}]

    def search_duplicates(self, project_key: str, summary_substring: str, max_results: int = 5) -> List[str]:
        snippet = summary_substring[:40].replace('"', '')
        jql = f'project = "{project_key}" AND summary ~ "{snippet}" ORDER BY created DESC'
        payload = {"jql": jql, "maxResults": max_results, "fields": ["key", "summary"]}
        res = self.post("/rest/api/3/search/jql", json_body=payload)
        return [i["key"] for i in res.get("issues", [])]


def build_issue_fields(project_key: str,
                       title: str,
                       issue_type_name: str,
                       priority_name: Optional[str],
                       labels: Optional[List[str]],
                       components: Optional[List[str]],
                       description_adf: Dict[str, Any],
                       extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    fields: Dict[str, Any] = {
        "project": {"key": project_key},
        "summary": title[:255],
        "issuetype": {"name": issue_type_name},
        "description": description_adf
    }
    if priority_name:
        fields["priority"] = {"name": priority_name}
    if labels:
        sanitized = [l.replace(" ", "-").lower() for l in labels if l]
        fields["labels"] = sanitized

    if components:
        fields["components"] = [{"name": c} for c in components]
    if extra:
        fields.update(extra)
    return fields
