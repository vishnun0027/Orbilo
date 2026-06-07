"""LLM configurations for Orbilo agents.

Uses tiered model routing:
- Primary (70B): Complex reasoning, tool-calling, Q&A
- Fast (8B): Intent classification, summaries, logging
"""

from crewai import LLM


def get_primary_llm() -> LLM:
    """Get the primary LLM for complex agent tasks."""
    return LLM(
        model="groq/llama-3.1-70b-versatile",
        temperature=0.2,
    )


def get_fast_llm() -> LLM:
    """Get the fast LLM for simple classification and summaries."""
    return LLM(
        model="groq/llama-3.1-8b-instant",
        temperature=0.1,
    )
