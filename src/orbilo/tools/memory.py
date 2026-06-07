"""Memory management tools for CrewAI agents.

Handles pinned contexts — plans, goals, and preferences that persist
until the user explicitly drops them.
"""

import json
from typing import Optional

from crewai.tools import tool

from orbilo.db import client as db
from orbilo.db.models import ContextCreate, ContextUpdate


@tool("Pin Context")
def pin_context_tool(
    title: str,
    content: str,
    context_type: str = "note",
) -> str:
    """Pin a context (plan, goal, preference, or note) to memory.

    Pinned contexts are loaded into every future interaction until dropped.

    Args:
        title: Short title for the context (required).
        content: Full content to remember (required).
        context_type: One of 'plan', 'goal', 'preference', 'note'. Defaults to 'note'.

    Returns:
        Confirmation message.
    """
    data = ContextCreate(
        context_type=context_type,
        title=title,
        content=content,
        pinned=True,
    )
    result = db.create_context(data)
    return f"Pinned {context_type}: '{title}' (ID: {result['id']})"


@tool("Drop Context")
def drop_context_tool(title: str) -> str:
    """Drop (unpin) a previously pinned context by title.

    Args:
        title: Title of the context to drop.

    Returns:
        Confirmation message.
    """
    contexts = db.get_active_contexts(pinned_only=False)
    matching = [
        c for c in contexts
        if title.lower() in c["title"].lower()
    ]
    if not matching:
        return f"No active context found matching '{title}'."

    data = ContextUpdate(status="dropped", pinned=False)
    db.update_context(matching[0]["id"], data)
    return f"Dropped context: '{matching[0]['title']}'"


@tool("List Pinned Contexts")
def list_contexts_tool() -> str:
    """List all currently pinned contexts (plans, goals, preferences, notes).

    Returns:
        JSON string of all active pinned contexts.
    """
    contexts = db.get_active_contexts(pinned_only=True)
    if not contexts:
        return "No pinned contexts. Your memory is empty."
    return json.dumps(contexts, indent=2, default=str)
