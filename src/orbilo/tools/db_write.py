"""Write database tools for CrewAI agents.

These tools are given to the Recorder Agent. They can CREATE and UPDATE data.
All inputs are validated through Pydantic models before any DB write.
"""

import json
from typing import Optional

from crewai.tools import tool

from orbilo.db import client as db
from orbilo.db.models import (
    DecisionCreate,
    LogCreate,
    ProjectCreate,
    ProjectUpdate,
    TaskCreate,
    TaskUpdate,
)


@tool("Create Project")
def create_project_tool(
    name: str,
    description: Optional[str] = None,
    status: str = "active",
    priority: int = 3,
    tags: Optional[str] = None,
    repo_url: Optional[str] = None,
) -> str:
    """Create a new project in Orbilo.

    Args:
        name: Project name (required).
        description: Brief description of the project.
        status: One of 'active', 'paused', 'done', 'archived'. Defaults to 'active'.
        priority: Priority level 1-5 (1=highest). Defaults to 3.
        tags: Comma-separated tags, e.g. 'python,web,learning'.
        repo_url: GitHub repository URL if applicable.

    Returns:
        Confirmation message with the created project details.
    """
    tag_list = [t.strip() for t in tags.split(",")] if tags else []

    # Extract GitHub owner/repo from URL if provided
    github_owner = None
    github_repo = None
    if repo_url and "github.com" in repo_url:
        parts = repo_url.rstrip("/").split("/")
        if len(parts) >= 2:
            github_repo = parts[-1]
            github_owner = parts[-2]

    data = ProjectCreate(
        name=name,
        description=description,
        status=status,
        priority=priority,
        tags=tag_list,
        repo_url=repo_url,
        github_owner=github_owner,
        github_repo=github_repo,
    )
    result = db.create_project(data)
    return f"Created project '{result['name']}' (ID: {result['id']})"


@tool("Update Project")
def update_project_tool(
    project_name: str,
    new_name: Optional[str] = None,
    description: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[int] = None,
    tags: Optional[str] = None,
) -> str:
    """Update an existing project.

    Args:
        project_name: Name of the project to update (required).
        new_name: New name for the project.
        description: New description.
        status: New status - 'active', 'paused', 'done', or 'archived'.
        priority: New priority 1-5.
        tags: New comma-separated tags (replaces existing).

    Returns:
        Confirmation message.
    """
    project = db.get_project_by_name(project_name)
    if not project:
        return f"No project found matching '{project_name}'."

    tag_list = [t.strip() for t in tags.split(",")] if tags else None

    data = ProjectUpdate(
        name=new_name,
        description=description,
        status=status,
        priority=priority,
        tags=tag_list,
    )
    result = db.update_project(project["id"], data)
    return f"Updated project '{result['name']}'"


@tool("Add Task")
def add_task_tool(
    project_name: str,
    title: str,
    description: Optional[str] = None,
    status: str = "todo",
    priority: int = 3,
    due_date: Optional[str] = None,
) -> str:
    """Add a new task to a project.

    Args:
        project_name: Name of the project to add the task to (required).
        title: Task title (required).
        description: Task description.
        status: One of 'todo', 'in_progress', 'done'. Defaults to 'todo'.
        priority: Priority 1-5. Defaults to 3.
        due_date: Due date in YYYY-MM-DD format.

    Returns:
        Confirmation message with task details.
    """
    project = db.get_project_by_name(project_name)
    if not project:
        return f"No project found matching '{project_name}'."

    data = TaskCreate(
        project_id=project["id"],
        title=title,
        description=description,
        status=status,
        priority=priority,
        due_date=due_date,
    )
    result = db.create_task(data)
    return f"Added task '{result['title']}' to project '{project['name']}'"


@tool("Update Task Status")
def update_task_tool(
    project_name: str,
    task_title: str,
    status: Optional[str] = None,
    priority: Optional[int] = None,
) -> str:
    """Update the status or priority of a task.

    Args:
        project_name: Name of the project containing the task.
        task_title: Title (or partial title) of the task to update.
        status: New status - 'todo', 'in_progress', or 'done'.
        priority: New priority 1-5.

    Returns:
        Confirmation message.
    """
    project = db.get_project_by_name(project_name)
    if not project:
        return f"No project found matching '{project_name}'."

    # Find the task by title within this project
    tasks = db.get_tasks(project_id=project["id"])
    matching = [
        t for t in tasks
        if task_title.lower() in t["title"].lower()
    ]
    if not matching:
        return f"No task matching '{task_title}' found in project '{project['name']}'."

    task = matching[0]
    data = TaskUpdate(status=status, priority=priority)
    result = db.update_task(task["id"], data)
    return f"Updated task '{result['title']}' - status: {result['status']}"


@tool("Add Progress Log")
def add_log_tool(
    project_name: str,
    message: str,
    task_title: Optional[str] = None,
) -> str:
    """Add a progress log entry for a project.

    Args:
        project_name: Name of the project (required).
        message: What was done or decided (required).
        task_title: Optional task this log relates to.

    Returns:
        Confirmation message.
    """
    project = db.get_project_by_name(project_name)
    if not project:
        return f"No project found matching '{project_name}'."

    task_id = None
    if task_title:
        tasks = db.get_tasks(project_id=project["id"])
        matching = [
            t for t in tasks
            if task_title.lower() in t["title"].lower()
        ]
        if matching:
            task_id = matching[0]["id"]

    data = LogCreate(
        project_id=project["id"],
        task_id=task_id,
        message=message,
        source="user",
    )
    db.add_log(data)
    return f"Logged: '{message}' on project '{project['name']}'"


@tool("Record Decision")
def add_decision_tool(
    project_name: str,
    decision: str,
    reasoning: Optional[str] = None,
    alternatives: Optional[str] = None,
) -> str:
    """Record a decision made for a project.

    Args:
        project_name: Name of the project (required).
        decision: What was decided (required).
        reasoning: Why this decision was made.
        alternatives: Comma-separated list of alternatives that were considered.

    Returns:
        Confirmation message.
    """
    project = db.get_project_by_name(project_name)
    if not project:
        return f"No project found matching '{project_name}'."

    alt_list = [a.strip() for a in alternatives.split(",")] if alternatives else []

    data = DecisionCreate(
        project_id=project["id"],
        decision=decision,
        reasoning=reasoning,
        alternatives=alt_list,
    )
    db.add_decision(data)
    return f"Decision recorded for '{project['name']}': {decision}"
