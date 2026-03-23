"""Data models matching the AI Registry OpenAPI schema."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class AgentRegistration:
    """Maps to AgentRegistrationRequest in the OpenAPI spec."""
    name: str
    url: str
    description: str = ""
    path: Optional[str] = None
    version: Optional[str] = None
    provider: Optional[dict[str, str]] = None
    skills: Optional[list[dict[str, Any]]] = None
    streaming: bool = False
    tags: list[str] | str = ""
    license: str = "N/A"
    visibility: str = "internal"
    protocolVersion: str = "1.0"

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"name": self.name, "url": self.url}
        d["description"] = self.description
        d["version"] = self.version or "0.0.0"
        d["protocolVersion"] = self.protocolVersion
        if self.path:
            d["path"] = self.path
        if self.provider:
            d["provider"] = self.provider
        if self.skills:
            d["skills"] = self.skills
        if self.streaming:
            d["streaming"] = self.streaming
        if self.tags:
            d["tags"] = self.tags
        if self.license != "N/A":
            d["license"] = self.license
        if self.visibility != "internal":
            d["visibility"] = self.visibility
        return d
