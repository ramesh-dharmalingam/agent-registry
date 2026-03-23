"""AI Registry Client - Python client for the AI Registry API."""

from .client import AIRegistryClient, APIError
from .models import AgentRegistration

__all__ = ["AIRegistryClient", "APIError", "AgentRegistration"]
