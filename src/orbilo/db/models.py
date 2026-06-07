"""Pydantic models for Orbilo database rows.

These models are used for:
1. Validating data before DB writes (input validation)
2. Parsing DB responses into typed objects
3. Serializing data for agent tool responses
"""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


# --- Projects ---

class ProjectCreate(BaseModel):
    """Schema for creating a new project."""

    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    status: str = Field(default="active", pattern=r"^(active|paused|done|archived)$")
    priority: int = Field(default=3, ge=1, le=5)
    tags: list[str] = Field(default_factory=list)
    repo_url: Optional[str] = None
    github_owner: Optional[str] = None
    github_repo: Optional[str] = None


class ProjectUpdate(BaseModel):
    """Schema for updating an existing project."""

    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    status: Optional[str] = Field(None, pattern=r"^(active|paused|done|archived)$")
    priority: Optional[int] = Field(None, ge=1, le=5)
    tags: Optional[list[str]] = None
    repo_url: Optional[str] = None
    github_owner: Optional[str] = None
    github_repo: Optional[str] = None


class Project(ProjectCreate):
    """Full project record from database."""

    id: str
    created_at: datetime
    updated_at: datetime


# --- Tasks ---

class TaskCreate(BaseModel):
    """Schema for creating a new task."""

    project_id: str
    title: str = Field(..., min_length=1, max_length=300)
    description: Optional[str] = None
    status: str = Field(default="todo", pattern=r"^(todo|in_progress|done)$")
    priority: int = Field(default=3, ge=1, le=5)
    due_date: Optional[date] = None


class TaskUpdate(BaseModel):
    """Schema for updating an existing task."""

    title: Optional[str] = Field(None, min_length=1, max_length=300)
    description: Optional[str] = None
    status: Optional[str] = Field(None, pattern=r"^(todo|in_progress|done)$")
    priority: Optional[int] = Field(None, ge=1, le=5)
    due_date: Optional[date] = None


class Task(TaskCreate):
    """Full task record from database."""

    id: str
    created_at: datetime
    updated_at: datetime


# --- Logs ---

class LogCreate(BaseModel):
    """Schema for creating a progress log."""

    project_id: str
    task_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=2000)
    source: str = Field(default="user", pattern=r"^(user|agent|research)$")


class Log(LogCreate):
    """Full log record from database."""

    id: str
    created_at: datetime


# --- Active Contexts (Pinned Memory) ---

class ContextCreate(BaseModel):
    """Schema for creating a pinned context."""

    context_type: str = Field(..., pattern=r"^(plan|goal|preference|note)$")
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)
    pinned: bool = True


class ContextUpdate(BaseModel):
    """Schema for updating a pinned context."""

    title: Optional[str] = Field(None, min_length=1, max_length=200)
    content: Optional[str] = None
    pinned: Optional[bool] = None
    status: Optional[str] = Field(None, pattern=r"^(active|archived|dropped)$")


class ActiveContext(ContextCreate):
    """Full active context record from database."""

    id: str
    status: str
    created_at: datetime
    updated_at: datetime


# --- Decisions ---

class DecisionCreate(BaseModel):
    """Schema for recording a decision."""

    project_id: str
    decision: str = Field(..., min_length=1)
    reasoning: Optional[str] = None
    alternatives: list[str] = Field(default_factory=list)


class Decision(DecisionCreate):
    """Full decision record from database."""

    id: str
    status: str
    created_at: datetime


# --- Conversations ---

class ConversationCreate(BaseModel):
    """Schema for starting a new conversation."""

    summary: Optional[str] = None


class Conversation(ConversationCreate):
    """Full conversation record from database."""

    id: str
    started_at: datetime


class MessageCreate(BaseModel):
    """Schema for adding a message to a conversation."""

    conversation_id: str
    role: str = Field(..., pattern=r"^(user|assistant|system|tool)$")
    content: str
    tool_calls: Optional[dict] = None


class Message(MessageCreate):
    """Full message record from database."""

    id: str
    created_at: datetime
