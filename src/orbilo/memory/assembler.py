"""Memory assembly and update logic.

Step 1 (assemble): Loads all relevant context before any agent runs.
Step 4 (update): Persists conversation and new facts after agent responds.
"""

import json
import logging
from typing import Any, Optional

from orbilo.config.settings import settings
from orbilo.db import client as db
from orbilo.db.models import MessageCreate


logger = logging.getLogger(__name__)


def assemble_memory(
    user_message: str,
    conversation_id: str,
) -> dict[str, Any]:
    """Assemble all memory context for the current request.

    Returns a dict with:
        - pinned_contexts: Always-loaded plans, goals, preferences
        - relevant_memories: Mem0 semantic search results
        - conversation_history: Recent messages from this conversation
    """
    # 1. Load pinned contexts from Supabase
    try:
        pinned = db.get_active_contexts(pinned_only=True)
    except Exception as e:
        logger.warning("Failed to load pinned contexts: %s", e)
        pinned = []

    # 2. Search Mem0 for relevant memories
    relevant_memories: list[dict[str, Any]] = []
    try:
        from mem0 import MemoryClient

        mem0_client = MemoryClient(api_key=settings.mem0_api_key)
        results = mem0_client.search(
            query=user_message,
            user_id=settings.user_id,
            limit=10,
        )
        if results:
            relevant_memories = results
    except ImportError:
        logger.debug("Mem0 not available, skipping semantic memory search")
    except Exception as e:
        logger.warning("Mem0 search failed: %s", e)

    # 3. Load recent conversation history
    history: list[dict[str, Any]] = []
    if conversation_id:
        try:
            history = db.get_recent_messages(
                conversation_id=conversation_id,
                limit=15,
            )
        except Exception as e:
            logger.warning("Failed to load conversation history: %s", e)

    return {
        "pinned_contexts": pinned,
        "relevant_memories": relevant_memories,
        "conversation_history": history,
    }


def format_context_for_prompt(memory: dict[str, Any]) -> str:
    """Format assembled memory into a string for injection into agent prompts."""
    parts: list[str] = []

    # Pinned contexts
    if memory["pinned_contexts"]:
        parts.append("## Active Plans & Goals")
        for ctx in memory["pinned_contexts"]:
            parts.append(f"### [{ctx['context_type'].upper()}] {ctx['title']}")
            parts.append(ctx["content"])
            parts.append("")

    # Mem0 memories
    if memory["relevant_memories"]:
        parts.append("## Relevant Memories")
        for mem in memory["relevant_memories"]:
            memory_text = mem.get("memory", str(mem))
            parts.append(f"- {memory_text}")
        parts.append("")

    # Conversation history
    if memory["conversation_history"]:
        parts.append("## Recent Conversation")
        for msg in memory["conversation_history"][-10:]:  # Last 10 messages
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            # Truncate long messages in context
            if len(content) > 500:
                content = content[:500] + "..."
            parts.append(f"**{role}**: {content}")
        parts.append("")

    return "\n".join(parts) if parts else "No prior context available."


def update_memory(
    conversation_id: str,
    user_message: str,
    assistant_response: str,
) -> None:
    """Post-response: persist conversation and extract new facts.

    Called as Step 4 of the Flow.
    """
    # 1. Store conversation messages
    try:
        db.add_message(MessageCreate(
            conversation_id=conversation_id,
            role="user",
            content=user_message,
        ))
        db.add_message(MessageCreate(
            conversation_id=conversation_id,
            role="assistant",
            content=assistant_response,
        ))
    except Exception as e:
        logger.warning("Failed to store conversation messages: %s", e)

    # 2. Let Mem0 extract and store new facts
    try:
        from mem0 import MemoryClient

        mem0_client = MemoryClient(api_key=settings.mem0_api_key)
        mem0_client.add(
            messages=[
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": assistant_response},
            ],
            user_id=settings.user_id,
        )
    except ImportError:
        logger.debug("Mem0 not available, skipping memory extraction")
    except Exception as e:
        logger.warning("Mem0 memory update failed: %s", e)
