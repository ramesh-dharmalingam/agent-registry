#!/usr/bin/env python3
"""Discover TextMaster from the registry and call its skills.

Usage:
    python call_textmaster.py summarize "Long text to summarize here..."
    python call_textmaster.py translate "Hello world" --lang es
    python call_textmaster.py generate "Write a haiku about coding"
"""

import argparse
import json
import os
import sys
import uuid
from pathlib import Path
from urllib.request import Request, urlopen

# Auto-load .env
_env = Path(__file__).parent / ".env"
if _env.exists():
    for line in _env.read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def discover_agent(query: str, token: str) -> dict:
    """Find an agent via the registry's semantic search."""
    from urllib.parse import urlencode
    url = f"http://localhost/api/agents/discover/semantic?{urlencode({'query': query, 'max_results': 1})}"
    req = Request(url, method="POST")
    req.add_header("X-Authorization", f"Bearer {token}")
    req.add_header("Content-Type", "application/json")
    with urlopen(req) as resp:
        data = json.loads(resp.read().decode())
    agents = data.get("agents", [])
    if not agents:
        print(f"No agent found for query: '{query}'", file=sys.stderr)
        sys.exit(1)
    return agents[0]


def call_agent(agent_url: str, skill_id: str, text: str, extra: dict = None) -> dict:
    """Send a JSON-RPC task to the agent."""
    payload = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": "message/send",
        "params": {
            "id": str(uuid.uuid4()),
            "skill_id": skill_id,
            "message": {
                "role": "user",
                "parts": [{"kind": "text", "text": text}],
            },
        },
    }
    if extra:
        payload["params"]["message"]["parts"].append({"kind": "data", "data": extra})

    data = json.dumps(payload).encode()
    print(agent_url)
    req = Request(agent_url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    with urlopen(req) as resp:
        return json.loads(resp.read().decode())


SKILL_MAP = {
    "summarize": "summarize-text",
    "translate": "translate-text",
    "generate": "generate-text",
}


def main():
    parser = argparse.ArgumentParser(description="Call TextMaster via the AI Registry")
    parser.add_argument("skill", choices=["summarize", "translate", "generate"])
    parser.add_argument("text", help="Input text or prompt")
    parser.add_argument("--lang", default="es", help="Target language for translation (default: es)")
    args = parser.parse_args()

    token = os.environ.get("AI_REGISTRY_TOKEN")
    if not token:
        print("Error: set AI_REGISTRY_TOKEN env var.", file=sys.stderr)
        sys.exit(1)

    # Step 1: Discover the agent from the registry
    print("Discovering agent from registry...")
    agent = discover_agent("text summarization translation generation", token)
    agent_url = agent["url"]
    print(f"  Found: {agent['name']} at {agent_url}")
    print(f"  Skills: {[s['name'] for s in agent.get('skills', [])]}")
    print()

    # Step 2: Call the agent
    skill_id = SKILL_MAP[args.skill]
    extra = {"target_lang": args.lang} if args.skill == "translate" else None

    print(f"Calling skill '{skill_id}'...")
    result = call_agent(agent_url, skill_id, args.text, extra)

    # Step 3: Extract and display the result
    task = result.get("result", result)
    status = task.get("status", {}).get("state", "unknown")
    artifacts = task.get("artifacts", [])

    print(f"  Status: {status}")
    for artifact in artifacts:
        for part in artifact.get("parts", []):
            if part.get("kind") == "text":
                print(f"\n--- Result ---\n{part['text']}\n")


if __name__ == "__main__":
    main()
