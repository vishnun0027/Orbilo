"""Supabase client singleton.

All database access goes through this module. The Supabase Python client
uses parameterized queries internally, preventing SQL injection.
"""

import logging
from functools import lru_cache
from typing import Any, Optional

from supabase import Client, create_client

from orbilo.config.settings import settings
from orbilo.db.models import (
    ActiveContext,
    ContextCreate,
    ContextUpdate,
    Conversation,
    Decision,
    DecisionCreate,
    Log,
    LogCreate,
    Message,
    MessageCreate,
    Project,
    ProjectCreate,
    ProjectUpdate,
    Task,
    TaskCreate,
    TaskUpdate,
)


logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    """Get or create the Supabase client singleton."""
    if not settings.supabase_url or not settings.supabase_key:
        raise RuntimeError(
            "SUPABASE_URL and SUPABASE_KEY must be set. See .env.example."
        )
    return create_client(settings.supabase_url, settings.supabase_key)


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------

def get_projects(
    status: Optional[str] = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Fetch projects, optionally filtered by status."""
    client = get_supabase_client()
    query = client.table("projects").select("*").order("updated_at", desc=True)
    if status:
        query = query.eq("status", status)
    result = query.limit(limit).execute()
    return result.data


def get_project_by_id(project_id: str) -> Optional[dict[str, Any]]:
    """Fetch a single project by ID."""
    client = get_supabase_client()
    result = (
        client.table("projects")
        .select("*")
        .eq("id", project_id)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def get_project_by_name(name: str) -> Optional[dict[str, Any]]:
    """Fetch a project by name (case-insensitive partial match)."""
    client = get_supabase_client()
    result = (
        client.table("projects")
        .select("*")
        .ilike("name", f"%{name}%")
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def create_project(data: ProjectCreate) -> dict[str, Any]:
    """Create a new project. Input validated via Pydantic model."""
    client = get_supabase_client()
    result = (
        client.table("projects")
        .insert(data.model_dump(exclude_none=True))
        .execute()
    )
    return result.data[0]


def update_project(project_id: str, data: ProjectUpdate) -> dict[str, Any]:
    """Update an existing project."""
    client = get_supabase_client()
    update_data = data.model_dump(exclude_none=True)
    if not update_data:
        raise ValueError("No fields to update")
    result = (
        client.table("projects")
        .update(update_data)
        .eq("id", project_id)
        .execute()
    )
    return result.data[0]


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------

def get_tasks(
    project_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Fetch tasks, optionally filtered by project and/or status."""
    client = get_supabase_client()
    query = client.table("tasks").select("*").order("created_at", desc=True)
    if project_id:
        query = query.eq("project_id", project_id)
    if status:
        query = query.eq("status", status)
    result = query.limit(limit).execute()
    return result.data


def get_task_by_id(task_id: str) -> Optional[dict[str, Any]]:
    """Fetch a single task by ID."""
    client = get_supabase_client()
    result = (
        client.table("tasks")
        .select("*")
        .eq("id", task_id)
        .limit(1)
        .execute()
    )
    return result.data[0] if result.data else None


def create_task(data: TaskCreate) -> dict[str, Any]:
    """Create a new task. Input validated via Pydantic model."""
    client = get_supabase_client()
    result = (
        client.table("tasks")
        .insert(data.model_dump(exclude_none=True))
        .execute()
    )
    return result.data[0]


def update_task(task_id: str, data: TaskUpdate) -> dict[str, Any]:
    """Update an existing task."""
    client = get_supabase_client()
    update_data = data.model_dump(exclude_none=True)
    if not update_data:
        raise ValueError("No fields to update")
    result = (
        client.table("tasks")
        .update(update_data)
        .eq("id", task_id)
        .execute()
    )
    return result.data[0]


# ---------------------------------------------------------------------------
# Logs
# ---------------------------------------------------------------------------

def get_logs(
    project_id: Optional[str] = None,
    limit: int = 30,
) -> list[dict[str, Any]]:
    """Fetch logs, optionally filtered by project."""
    client = get_supabase_client()
    query = client.table("logs").select("*").order("created_at", desc=True)
    if project_id:
        query = query.eq("project_id", project_id)
    result = query.limit(limit).execute()
    return result.data


def add_log(data: LogCreate) -> dict[str, Any]:
    """Add a progress log entry."""
    client = get_supabase_client()
    result = (
        client.table("logs")
        .insert(data.model_dump(exclude_none=True))
        .execute()
    )
    return result.data[0]


# ---------------------------------------------------------------------------
# Conversations & Messages
# ---------------------------------------------------------------------------

def create_conversation() -> dict[str, Any]:
    """Start a new conversation."""
    client = get_supabase_client()
    result = client.table("conversations").insert({}).execute()
    return result.data[0]


def add_message(data: MessageCreate) -> dict[str, Any]:
    """Add a message to a conversation."""
    client = get_supabase_client()
    result = (
        client.table("messages")
        .insert(data.model_dump(exclude_none=True))
        .execute()
    )
    return result.data[0]


def get_recent_messages(
    conversation_id: str,
    limit: int = 15,
) -> list[dict[str, Any]]:
    """Get recent messages from a conversation."""
    client = get_supabase_client()
    result = (
        client.table("messages")
        .select("*")
        .eq("conversation_id", conversation_id)
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    # Return in chronological order
    return list(reversed(result.data))


# ---------------------------------------------------------------------------
# Active Contexts (Pinned Memory)
# ---------------------------------------------------------------------------

def get_active_contexts(pinned_only: bool = True) -> list[dict[str, Any]]:
    """Get active contexts, optionally only pinned ones."""
    client = get_supabase_client()
    query = (
        client.table("active_contexts")
        .select("*")
        .eq("status", "active")
    )
    if pinned_only:
        query = query.eq("pinned", True)
    result = query.order("created_at", desc=True).execute()
    return result.data


def create_context(data: ContextCreate) -> dict[str, Any]:
    """Create a new pinned context."""
    client = get_supabase_client()
    result = (
        client.table("active_contexts")
        .insert(data.model_dump(exclude_none=True))
        .execute()
    )
    return result.data[0]


def update_context(context_id: str, data: ContextUpdate) -> dict[str, Any]:
    """Update a pinned context."""
    client = get_supabase_client()
    update_data = data.model_dump(exclude_none=True)
    if not update_data:
        raise ValueError("No fields to update")
    result = (
        client.table("active_contexts")
        .update(update_data)
        .eq("id", context_id)
        .execute()
    )
    return result.data[0]


# ---------------------------------------------------------------------------
# Decisions
# ---------------------------------------------------------------------------

def add_decision(data: DecisionCreate) -> dict[str, Any]:
    """Record a decision."""
    client = get_supabase_client()
    # Convert alternatives list to JSON-compatible format
    insert_data = data.model_dump(exclude_none=True)
    result = (
        client.table("decisions")
        .insert(insert_data)
        .execute()
    )
    return result.data[0]


def get_decisions(
    project_id: Optional[str] = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Get decisions, optionally filtered by project."""
    client = get_supabase_client()
    query = client.table("decisions").select("*").order("created_at", desc=True)
    if project_id:
        query = query.eq("project_id", project_id)
    result = query.limit(limit).execute()
    return result.data
