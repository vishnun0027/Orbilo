"""Orbilo Flow — the main orchestration pipeline.

4-step deterministic flow:
1. Assemble Memory — load pinned contexts, Mem0, conversation history
2. Classify Intent — route to the right crew (cheap LLM call)
3. Execute Crew — run the appropriate agent crew
4. Update Memory — persist conversation, extract new facts
"""

import json
import logging

from crewai import LLM
from crewai.flow.flow import Flow, listen, start

from orbilo.config.llms import get_fast_llm
from orbilo.config.settings import settings
from orbilo.crews.qa.crew import run_qa
from orbilo.crews.recorder.crew import run_recorder
from orbilo.db import client as db
from orbilo.db.models import ContextCreate, ContextUpdate
from orbilo.flow.state import AppState
from orbilo.memory.assembler import (
    assemble_memory,
    format_context_for_prompt,
    update_memory,
)
from orbilo.tools.memory import drop_context_tool, list_contexts_tool, pin_context_tool


logger = logging.getLogger(__name__)


# Intent classification prompt
CLASSIFY_PROMPT = """Classify the user's message into exactly ONE of these categories:

- "query" — The user is asking a question about their projects, tasks, status, or history
- "record" — The user is reporting progress, creating a project/task, or making an update
- "research" — The user wants you to research a topic, compare tools, or find information
- "memory_management" — The user wants to pin/drop/list remembered contexts

User message: {message}

Respond with ONLY the category name, nothing else. One word."""


class OrbiloFlow(Flow[AppState]):
    """Main Orbilo flow — processes a single user message through the pipeline."""

    @start()
    def assemble_context(self):
        """Step 1: Load all relevant memory before any agent runs."""
        logger.info("Step 1: Assembling memory context")

        memory = assemble_memory(
            user_message=self.state.user_message,
            conversation_id=self.state.conversation_id,
        )

        self.state.pinned_contexts = memory["pinned_contexts"]
        self.state.relevant_memories = memory["relevant_memories"]
        self.state.conversation_history = memory["conversation_history"]

        logger.info(
            "Memory assembled: %d pinned, %d memories, %d history messages",
            len(self.state.pinned_contexts),
            len(self.state.relevant_memories),
            len(self.state.conversation_history),
        )

    @listen(assemble_context)
    def classify_intent(self):
        """Step 2: Classify the user's intent using a cheap, fast LLM call."""
        logger.info("Step 2: Classifying intent")

        fast_llm = get_fast_llm()
        prompt = CLASSIFY_PROMPT.format(message=self.state.user_message)

        try:
            response = fast_llm.call(messages=[{"role": "user", "content": prompt}])
            intent = response.strip().lower().strip('"').strip("'")

            # Validate the intent
            valid_intents = {"query", "record", "research", "memory_management"}
            if intent not in valid_intents:
                logger.warning("Invalid intent '%s', defaulting to 'query'", intent)
                intent = "query"

            self.state.intent = intent
            logger.info("Intent classified: %s", intent)

        except Exception as e:
            logger.error("Intent classification failed: %s", e)
            self.state.intent = "query"  # Safe default

    @listen(classify_intent)
    def execute_crew(self):
        """Step 3: Route to and execute the appropriate crew."""
        logger.info("Step 3: Executing crew for intent '%s'", self.state.intent)

        # Build context string for agents
        context = format_context_for_prompt({
            "pinned_contexts": self.state.pinned_contexts,
            "relevant_memories": self.state.relevant_memories,
            "conversation_history": self.state.conversation_history,
        })

        try:
            if self.state.intent == "query":
                self.state.agent_used = "Q&A Analyst"
                self.state.result = run_qa(self.state.user_message, context)

            elif self.state.intent == "record":
                self.state.agent_used = "Recorder"
                self.state.result = run_recorder(self.state.user_message, context)

            elif self.state.intent == "research":
                # Research crew not yet implemented — fall back to Q&A
                self.state.agent_used = "Q&A Analyst (research fallback)"
                self.state.result = run_qa(
                    f"Research request: {self.state.user_message}", context
                )

            elif self.state.intent == "memory_management":
                self.state.agent_used = "Memory Manager"
                self.state.result = self._handle_memory_command()

            else:
                self.state.result = "I'm not sure how to handle that request."

        except Exception as e:
            logger.error("Crew execution failed: %s", e)
            self.state.result = (
                f"I encountered an error processing your request. "
                f"Error: {type(e).__name__}: {e}"
            )

        logger.info("Crew result: %s", self.state.result[:200])

    @listen(execute_crew)
    def persist_memory(self):
        """Step 4: Store conversation and extract new facts."""
        logger.info("Step 4: Updating memory")

        if self.state.conversation_id:
            update_memory(
                conversation_id=self.state.conversation_id,
                user_message=self.state.user_message,
                assistant_response=self.state.result,
            )

    def _handle_memory_command(self) -> str:
        """Handle memory management commands directly (no agent needed)."""
        msg = self.state.user_message.lower()

        if any(word in msg for word in ["list", "show", "what", "pinned"]):
            return list_contexts_tool.run()

        if any(word in msg for word in ["drop", "forget", "remove", "unpin"]):
            # Extract what to drop — everything after the keyword
            for keyword in ["drop", "forget", "remove", "unpin"]:
                if keyword in msg:
                    title = msg.split(keyword, 1)[1].strip().strip('"').strip("'")
                    if title:
                        return drop_context_tool.run(title=title)
            return "Please specify what to drop. Example: 'Drop the backend plan'"

        if any(word in msg for word in ["remember", "pin", "save", "keep"]):
            # For pinning, we need the content — extract it
            for keyword in ["remember", "pin", "save", "keep"]:
                if keyword in msg:
                    content = msg.split(keyword, 1)[1].strip()
                    if content:
                        # Use first line as title, rest as content
                        lines = content.split("\n", 1)
                        title = lines[0].strip()[:100]
                        body = lines[1].strip() if len(lines) > 1 else content
                        return pin_context_tool.run(
                            title=title,
                            content=body,
                            context_type="note",
                        )
            return "Please specify what to remember. Example: 'Remember: use Groq for all LLM calls'"

        return "Memory commands: 'list pinned', 'remember [content]', 'drop [title]'"
