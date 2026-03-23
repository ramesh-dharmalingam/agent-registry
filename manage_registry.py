#!/usr/bin/env python3
"""CLI for managing the AI Registry.

Usage:
    python manage_registry.py register
    python manage_registry.py list-agents
    python manage_registry.py list-agents --query "TextMaster"
    python manage_registry.py get-agent --path textmaster
    python manage_registry.py update-agent --path textmaster --name "TextMaster v2" --version "0.2.0"
    python manage_registry.py delete-agent --path textmaster
    python manage_registry.py search --query "text summarization"
    python manage_registry.py discover --skills summarize-text translate-text
    python manage_registry.py toggle-agent --path textmaster

Set AI_REGISTRY_TOKEN env var or pass --token.
"""

import argparse
import json
import os
import sys
from pathlib import Path

# Auto-load .env if present
_env_file = Path(__file__).parent / ".env"
if _env_file.exists():
    for line in _env_file.read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

from ai_registry_client import AIRegistryClient, APIError, AgentRegistration


def fmt(data, indent=2):
    """Pretty-print JSON-serializable data."""
    print(json.dumps(data, indent=indent, default=str))


def cmd_register(client: AIRegistryClient, _args):
    """Register the TextMaster agent."""
    agent = AgentRegistration(
        name="TextMaster",
        url="http://localhost:8090",
        description="AI agent for text summarization, translation, and generation.",
        version="0.1.0",
        provider={"organization": "Acme Corp", "url": "https://textmaster.ai"},
        skills=[
            {"id": "summarize-text", "name": "Summarize Text", "description": "Condense long text into concise summaries", "tags": ["nlp", "summarization"]},
            {"id": "translate-text", "name": "Translate Text", "description": "Translate text between languages", "tags": ["nlp", "translation"]},
            {"id": "generate-text", "name": "Generate Text", "description": "Generate text from prompts", "tags": ["nlp", "generation"]},
        ],
        tags=["nlp", "text-processing", "ai"],
        visibility="public",
    )
    result = client.register_agent(agent)
    print("TextMaster registered successfully:")
    fmt(result)


def cmd_list_agents(client: AIRegistryClient, args):
    result = client.list_agents(query=getattr(args, "query", None))
    fmt(result)


def cmd_get_agent(client: AIRegistryClient, args):
    result = client.get_agent(args.path)
    fmt(result)


def cmd_update_agent(client: AIRegistryClient, args):
    # Fetch current agent to preserve existing fields
    current = client.get_agent(args.path)
    skills = current.get("skills", [])
    if skills:
        for s in skills:
            s.setdefault("tags", [])
            for key in list(s.keys()):
                if s[key] is None:
                    del s[key]
    provider = current.get("provider")
    if isinstance(provider, str):
        provider = {"organization": provider}
    agent = AgentRegistration(
        name=args.name or current.get("name", ""),
        url=args.url or current.get("url", ""),
        description=args.description if args.description is not None else current.get("description", ""),
        version=args.version or current.get("version", "0.0.0"),
        provider=provider,
        skills=skills,
        tags=args.tags.split(",") if args.tags else current.get("tags", []),
        visibility=current.get("visibility", "internal"),
    )
    # Try PUT first; fall back to delete + re-register if server errors
    try:
        result = client.update_agent(args.path, agent)
    except APIError as e:
        if e.status == 500:
            print("PUT returned 500 (server bug), using delete + re-register...")
            client.delete_agent(args.path)
            result = client.register_agent(agent)
        else:
            raise
    print("Agent updated:")
    fmt(result)



def cmd_delete_agent(client: AIRegistryClient, args):
    client.delete_agent(args.path)
    print(f"Agent '{args.path}' deleted.")


def cmd_search(client: AIRegistryClient, args):
    result = client.discover_semantic(args.query, max_results=args.max_results)
    fmt(result)


def cmd_discover(client: AIRegistryClient, args):
    result = client.discover_by_skills(args.skills, tags=args.tags, max_results=args.max_results)
    fmt(result)


def cmd_toggle(client: AIRegistryClient, args):
    result = client.toggle_agent(args.path)
    print("Agent toggled:")
    fmt(result)


# ── Skill commands ──────────────────────────────────────────

def cmd_list_skills(client: AIRegistryClient, _args):
    result = client.list_skills()
    fmt(result)


def cmd_get_skill(client: AIRegistryClient, args):
    result = client.get_skill(args.path)
    fmt(result)


def cmd_register_skill(client: AIRegistryClient, args):
    tags = args.tags.split(",") if args.tags else None
    result = client.register_skill(
        name=args.name,
        description=args.description,
        skill_md_url=args.skill_md_url,
        tags=tags,
        visibility=args.visibility,
    )
    print("Skill registered:")
    fmt(result)


def cmd_delete_skill(client: AIRegistryClient, args):
    client.delete_skill(args.path)
    print(f"Skill '{args.path}' deleted.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage the AI Registry")
    parser.add_argument("--base-url", default="http://localhost", help="API base URL")
    parser.add_argument("--token", help="Bearer token (or set AI_REGISTRY_TOKEN env var)")
    sub = parser.add_subparsers(dest="command", required=True)

    # register
    sub.add_parser("register", help="Register the TextMaster agent")

    # list-agents
    p_list = sub.add_parser("list-agents", help="List all agents")
    p_list.add_argument("--query", help="Filter agents by name")

    # get-agent
    p_get = sub.add_parser("get-agent", help="Get agent details")
    p_get.add_argument("--path", required=True, help="Agent path")

    # update-agent
    p_upd = sub.add_parser("update-agent", help="Update an agent")
    p_upd.add_argument("--path", required=True, help="Agent path")
    p_upd.add_argument("--name", help="New name")
    p_upd.add_argument("--description", help="New description")
    p_upd.add_argument("--version", help="New version")
    p_upd.add_argument("--url", help="New URL")
    p_upd.add_argument("--tags", help="Comma-separated tags")

    # delete-agent
    p_del = sub.add_parser("delete-agent", help="Delete an agent")
    p_del.add_argument("--path", required=True, help="Agent path")

    # search (semantic)
    p_search = sub.add_parser("search", help="Semantic search for agents")
    p_search.add_argument("--query", required=True, help="Natural language query")
    p_search.add_argument("--max-results", type=int, default=10)

    # discover (by skills)
    p_disc = sub.add_parser("discover", help="Discover agents by skills")
    p_disc.add_argument("--skills", nargs="+", required=True, help="Skill names")
    p_disc.add_argument("--tags", nargs="+", help="Tag filters")
    p_disc.add_argument("--max-results", type=int, default=10)

    # toggle
    p_tog = sub.add_parser("toggle-agent", help="Toggle agent enabled/disabled")
    p_tog.add_argument("--path", required=True, help="Agent path")

    # list-skills
    sub.add_parser("list-skills", help="List all skills")

    # get-skill
    p_gs = sub.add_parser("get-skill", help="Get skill details")
    p_gs.add_argument("--path", required=True, help="Skill path (e.g. summarize-text)")

    # register-skill
    p_rs = sub.add_parser("register-skill", help="Register a skill")
    p_rs.add_argument("--name", required=True, help="Skill name")
    p_rs.add_argument("--description", required=True, help="Skill description")
    p_rs.add_argument("--skill-md-url", required=True, help="Public HTTPS URL to SKILL.md")
    p_rs.add_argument("--tags", help="Comma-separated tags")
    p_rs.add_argument("--visibility", default="public", help="Visibility (default: public)")

    # delete-skill
    p_ds = sub.add_parser("delete-skill", help="Delete a skill")
    p_ds.add_argument("--path", required=True, help="Skill path")

    return parser


COMMANDS = {
    "register": cmd_register,
    "list-agents": cmd_list_agents,
    "get-agent": cmd_get_agent,
    "update-agent": cmd_update_agent,
    "delete-agent": cmd_delete_agent,
    "search": cmd_search,
    "discover": cmd_discover,
    "toggle-agent": cmd_toggle,
    "list-skills": cmd_list_skills,
    "get-skill": cmd_get_skill,
    "register-skill": cmd_register_skill,
    "delete-skill": cmd_delete_skill,
}


def main():
    parser = build_parser()
    args = parser.parse_args()
    token = args.token or os.environ.get("AI_REGISTRY_TOKEN")
    if not token:
        print("Error: provide --token or set AI_REGISTRY_TOKEN env var.", file=sys.stderr)
        sys.exit(1)
    client = AIRegistryClient(args.base_url, token=token)

    try:
        COMMANDS[args.command](client, args)
    except APIError as e:
        print(f"API Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
