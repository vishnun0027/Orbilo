"""Read-only database tools for CrewAI agents.

These tools are given to the Q&A Agent. They can only READ data.
No write operations are exposed here — enforced at the tool-binding level.
"""

import json
from typing import Optional

from crewai.tools import tool

from orbilo.db import client as db


@tool("Get Projects")
def get_projects_tool(status: Optional[str] = None) -> str:
    """Fetch all projects, optionally filtered by status.

    Args:
        status: Filter by status - 'active', 'paused', 'done', or 'archived'.
                Leave empty to get all projects.

    Returns:
        JSON string of project records.
    """
    projects = db.get_projects(status=status)
    if not projects:
        return "No projects found."
    return json.dumps(projects, indent=2, default=str)


@tool("Get Project Details")
def get_project_details_tool(project_name: str) -> str:
    """Get detailed information about a specific project by name.

    Args:
        project_name: The name (or partial name) of the project to look up.

    Returns:
        JSON string of the project record, or a not-found message.
    """
    project = db.get_project_by_name(project_name)
    if not project:
        return f"No project found matching '{project_name}'."
    return json.dumps(project, indent=2, default=str)


@tool("Get Tasks")
def get_tasks_tool(
    project_name: Optional[str] = None,
    status: Optional[str] = None,
) -> str:
    """Fetch tasks, optionally filtered by project name and/or status.

    Args:
        project_name: Filter tasks by project name. Leave empty for all tasks.
        status: Filter by status - 'todo', 'in_progress', or 'done'.

    Returns:
        JSON string of task records.
    """
    project_id = None
    if project_name:
        project = db.get_project_by_name(project_name)
        if not project:
            return f"No project found matching '{project_name}'."
        project_id = project["id"]

    tasks = db.get_tasks(project_id=project_id, status=status)
    if not tasks:
        return "No tasks found matching the criteria."
    return json.dumps(tasks, indent=2, default=str)


@tool("Get Logs")
def get_logs_tool(project_name: Optional[str] = None) -> str:
    """Fetch progress logs, optionally filtered by project name.

    Args:
        project_name: Filter logs by project name. Leave empty for all logs.

    Returns:
        JSON string of log records.
    """
    project_id = None
    if project_name:
        project = db.get_project_by_name(project_name)
        if not project:
            return f"No project found matching '{project_name}'."
        project_id = project["id"]

    logs = db.get_logs(project_id=project_id)
    if not logs:
        return "No logs found."
    return json.dumps(logs, indent=2, default=str)


@tool("Get Decisions")
def get_decisions_tool(project_name: Optional[str] = None) -> str:
    """Fetch recorded decisions, optionally filtered by project name.

    Args:
        project_name: Filter decisions by project name.

    Returns:
        JSON string of decision records.
    """
    project_id = None
    if project_name:
        project = db.get_project_by_name(project_name)
        if not project:
            return f"No project found matching '{project_name}'."
        project_id = project["id"]

    decisions = db.get_decisions(project_id=project_id)
    if not decisions:
        return "No decisions recorded."
    return json.dumps(decisions, indent=2, default=str)
