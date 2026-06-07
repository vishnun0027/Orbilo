"""Chainlit chat application for Orbilo.

This is the chat handler that Chainlit uses to process messages.
Each message triggers the OrbiloFlow pipeline.
"""

import logging
import uuid

import chainlit as cl

from orbilo.db import client as db
from orbilo.flow.orbilo_flow import OrbiloFlow


logger = logging.getLogger(__name__)


@cl.on_chat_start
async def on_chat_start():
    """Initialize a new chat session."""
    # Create a new conversation in the database
    try:
        conversation = db.create_conversation()
        cl.user_session.set("conversation_id", conversation["id"])
        logger.info("New conversation started: %s", conversation["id"])
    except Exception as e:
        # If DB is not set up yet, use a temporary ID
        temp_id = str(uuid.uuid4())
        cl.user_session.set("conversation_id", temp_id)
        logger.warning("Could not create DB conversation: %s. Using temp ID.", e)

    await cl.Message(
        content=(
            "👋 **Hey! I'm Orbilo**, your personal project second brain.\n\n"
            "I can help you:\n"
            "- 📊 **Track projects** — \"Create a project called Portfolio App\"\n"
            "- ✅ **Manage tasks** — \"Add a task to Orbilo: Set up database\"\n"
            "- 📝 **Log progress** — \"I finished the auth module on Project X\"\n"
            "- ❓ **Answer questions** — \"What projects am I working on?\"\n"
            "- 🧠 **Remember things** — \"Remember: use Groq for all LLM calls\"\n\n"
            "What are you working on?"
        )
    ).send()


@cl.on_message
async def on_message(message: cl.Message):
    """Process a user message through the Orbilo Flow."""
    conversation_id = cl.user_session.get("conversation_id", "")

    # Show thinking indicator
    msg = cl.Message(content="")
    await msg.send()

    try:
        # Run the Orbilo Flow
        flow = OrbiloFlow()
        flow.state.user_message = message.content
        flow.state.conversation_id = conversation_id

        # Execute the flow (synchronous — runs in thread)
        result = await cl.make_async(flow.kickoff)()

        # Get the response from flow state
        response = flow.state.result

        # Add metadata about which agent was used
        agent_info = flow.state.agent_used
        if agent_info:
            response += f"\n\n---\n*Agent: {agent_info} | Intent: {flow.state.intent}*"

        msg.content = response
        await msg.update()

    except Exception as e:
        logger.error("Error processing message: %s", e, exc_info=True)
        msg.content = (
            f"Sorry, I encountered an error: {type(e).__name__}.\n"
            "Please check that your API keys are configured in `.env`."
        )
        await msg.update()
