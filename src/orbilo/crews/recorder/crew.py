"""Recorder Crew — handles all write operations to the database."""

from crewai import Agent, Crew, Process, Task

from orbilo.config.llms import get_primary_llm
from orbilo.tools.db_read import get_project_details_tool, get_projects_tool, get_tasks_tool
from orbilo.tools.db_write import (
    add_decision_tool,
    add_log_tool,
    add_task_tool,
    create_project_tool,
    update_project_tool,
    update_task_tool,
)


def run_recorder(user_message: str, context: str) -> str:
    """Run the Recorder crew to process a write request."""
    llm = get_primary_llm()

    recorder = Agent(
        role="Project Recorder",
        goal=(
            "Parse the user's message to identify what they want to create, update, "
            "or log, then execute the appropriate database write operations."
        ),
        backstory=(
            "You are the user's project recorder. When they tell you about progress, "
            "new projects, tasks, or decisions, you extract the structured data and "
            "write it to the database. You always confirm what you wrote back to the user. "
            "You have read tools to look up existing projects and tasks before writing."
        ),
        tools=[
            # Read tools (to look up existing data before writing)
            get_projects_tool,
            get_project_details_tool,
            get_tasks_tool,
            # Write tools
            create_project_tool,
            update_project_tool,
            add_task_tool,
            update_task_tool,
            add_log_tool,
            add_decision_tool,
        ],
        llm=llm,
        verbose=True,
        max_iter=5,
    )

    task = Task(
        description=(
            f"Parse the user's message and perform the appropriate database write "
            f"operations. Look up existing projects/tasks as needed before writing.\n\n"
            f"User's message: {user_message}\n\n"
            f"Context from memory:\n{context}"
        ),
        expected_output=(
            "A confirmation of what was written to the database, including the "
            "project name, task title, or log message that was created or updated."
        ),
        agent=recorder,
    )

    crew = Crew(
        agents=[recorder],
        tasks=[task],
        process=Process.sequential,
        verbose=True,
    )

    result = crew.kickoff()
    return str(result)
