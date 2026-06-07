"""Pydantic state model for the Orbilo Flow.

Shared across all flow steps — this is the single source of truth
for a request's lifecycle.
"""

from typing import Any, Optional

from pydantic import BaseModel, Field


class AppState(BaseModel):
    """State passed through each step of the Orbilo Flow."""

    # Input
    user_message: str = ""
    conversation_id: str = ""

    # Memory (assembled in Step 1)
    pinned_contexts: list[dict[str, Any]] = Field(default_factory=list)
    relevant_memories: list[dict[str, Any]] = Field(default_factory=list)
    conversation_history: list[dict[str, Any]] = Field(default_factory=list)

    # Classification (Step 2)
    intent: str = ""  # query, record, research, memory_management

    # Execution (Step 3)
    result: str = ""

    # Metadata
    agent_used: str = ""
    tools_called: list[str] = Field(default_factory=list)
