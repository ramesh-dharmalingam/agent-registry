"""HTTP client for the AI Registry API."""

from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .models import AgentRegistration


class APIError(Exception):
    def __init__(self, status: int, detail: Any):
        self.status = status
        self.detail = detail
        super().__init__(f"HTTP {status}: {detail}")


class AIRegistryClient:
    """Client for the AI Registry API (zero external dependencies)."""

    def __init__(self, base_url: str = "http://localhost", token: str | None = None):
        self.base_url = base_url.rstrip("/")
        self._api = f"{self.base_url}/api"
        self._token = token
    def _request(self, method: str, path: str, body: dict | None = None, params: dict | None = None) -> Any:
        url = f"{self._api}{path}"
        if params:
            from urllib.parse import urlencode
            qs = urlencode({k: v for k, v in params.items() if v is not None})
            if qs:
                url = f"{url}?{qs}"

        data = json.dumps(body).encode() if body else None
        req = Request(url, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json")
        if self._token:
            req.add_header("X-Authorization", f"Bearer {self._token}")

        try:
            with urlopen(req) as resp:
                raw = resp.read().decode()
                if resp.status == 204 or not raw:
                    return None
                return json.loads(raw)
        except HTTPError as e:
            detail = e.read().decode() if e.fp else str(e)
            raise APIError(e.code, detail) from e

    # ── Agents ──────────────────────────────────────────────

    def register_agent(self, agent: AgentRegistration) -> dict:
        return self._request("POST", "/agents/register", body=agent.to_dict())

    def list_agents(self, query: str | None = None, enabled_only: bool = False) -> list[dict]:
        params: dict[str, Any] = {}
        if query:
            params["query"] = query
        if enabled_only:
            params["enabled_only"] = "true"
        return self._request("GET", "/agents", params=params or None)

    def get_agent(self, path: str) -> dict:
        return self._request("GET", f"/agents/{path}")

    def update_agent(self, path: str, agent: AgentRegistration) -> dict:
        return self._request("PUT", f"/agents/{path}", body=agent.to_dict())

    def delete_agent(self, path: str) -> None:
        self._request("DELETE", f"/agents/{path}")

    def discover_by_skills(self, skills: list[str], tags: list[str] | None = None, max_results: int = 10) -> list[dict]:
        body: dict[str, Any] = {"skills": skills}
        if tags:
            body["tags"] = tags
        return self._request("POST", "/agents/discover", body=body, params={"max_results": max_results})

    def discover_semantic(self, query: str, max_results: int = 10) -> list[dict]:
        return self._request("POST", "/agents/discover/semantic", params={"query": query, "max_results": max_results})

    def toggle_agent(self, path: str) -> dict:
        """Toggle agent enabled/disabled. Note: requires browser session with CSRF token."""
        return self._request("POST", f"/agents/{path}/toggle")

    # ── Skills ──────────────────────────────────────────────

    def list_skills(self) -> dict:
        return self._request("GET", "/skills")

    def get_skill(self, path: str) -> dict:
        return self._request("GET", f"/skills/{path}")

    def register_skill(self, name: str, description: str, skill_md_url: str,
                        tags: list[str] | None = None, visibility: str = "public") -> dict:
        body: dict[str, Any] = {
            "name": name,
            "description": description,
            "skill_md_url": skill_md_url,
        }
        if tags:
            body["tags"] = tags
        if visibility:
            body["visibility"] = visibility
        return self._request("POST", "/skills", body=body)

    def delete_skill(self, path: str) -> None:
        self._request("DELETE", f"/skills/{path}")
