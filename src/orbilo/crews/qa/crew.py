"""Q&A Crew — read-only project question answering."""

from crewai import Agent, Crew, Process, Task

from orbilo.config.llms import get_primary_llm
from orbilo.tools.db_read import (
    get_decisions_tool,
    get_logs_tool,
    get_project_details_tool,
    get_projects_tool,
    get_tasks_tool,
)


def create_qa_crew() -> Crew:
    """Create the Q&A crew with a single Analyst agent.

    This crew is READ-ONLY — no write tools are provided.
    """
    llm = get_primary_llm()

    analyst = Agent(
        role="Project Analyst",
        goal=(
            "Answer questions about the user's projects, tasks, and progress "
            "accurately by querying the database and synthesizing grounded answers."
        ),
        backstory=(
            "You are the user's personal project analyst. You have access to their "
            "complete project database including projects, tasks, progress logs, "
            "and decisions. You answer questions factually based on the data available. "
            "If data is insufficient, you say 'I don't have enough information' rather "
            "than guessing. You always cite which projects or tasks you referenced."
        ),
        tools=[
            get_projects_tool,
            get_project_details_tool,
            get_tasks_tool,
            get_logs_tool,
            get_decisions_tool,
        ],
        llm=llm,
        verbose=True,
        max_iter=5,  # Guard against runaway agent loops
    )

    # Task is created dynamically with context in the Flow
    return Crew(
        agents=[analyst],
        tasks=[],  # Tasks added dynamically
        process=Process.sequential,
        verbose=True,
    )


def run_qa(user_message: str, context: str) -> str:
    """Run the Q&A crew with a specific question and context."""
    llm = get_primary_llm()

    analyst = Agent(
        role="Project Analyst",
        goal=(
            "Answer questions about the user's projects, tasks, and progress "
            "accurately by querying the database and synthesizing grounded answers."
        ),
        backstory=(
            "You are the user's personal project analyst. You have access to their "
            "complete project database including projects, tasks, progress logs, "
            "and decisions. You answer questions factually based on the data available. "
            "If data is insufficient, you say 'I don't have enough information' rather "
            "than guessing. You always cite which projects or tasks you referenced."
        ),
        tools=[
            get_projects_tool,
            get_project_details_tool,
            get_tasks_tool,
            get_logs_tool,
            get_decisions_tool,
        ],
        llm=llm,
        verbose=True,
        max_iter=5,
    )

    task = Task(
        description=(
            f"Answer the user's question about their projects using the available "
            f"database tools. Always ground your answer in actual data from the tools.\n\n"
            f"User's question: {user_message}\n\n"
            f"Context from memory:\n{context}"
        ),
        expected_output=(
            "A clear, concise answer to the user's question, citing specific projects, "
            "tasks, or logs that support the answer. If the data is insufficient, "
            "clearly state what information is missing."
        ),
        agent=analyst,
    )

    crew = Crew(
        agents=[analyst],
        tasks=[task],
        process=Process.sequential,
        verbose=True,
    )

    result = crew.kickoff()
    return str(result)
