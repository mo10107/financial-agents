"""
This module defines the root agent that orchestrates the Profile and Eligibility Agents.
"""

from google.adk.agents import SequentialAgent
from google.adk.agents.callback_context import CallbackContext
from google.genai import types
from functools import lru_cache

from .profile_agent import profile_agent
from .eligibility_agent import eligibility_agent

from .errors import InputValidationError
from .config import get_settings

from arize.otel import register
from openinference.instrumentation.google_adk import GoogleADKInstrumentor

settings = get_settings()

tracer_provider = register(
    space_id=settings.ARIZE_SPACE_ID,
    api_key=settings.ARIZE_API_KEY,
    project_name=settings.ARIZE_PROJECT_NAME,
)
GoogleADKInstrumentor().instrument(tracer_provider=tracer_provider)


@lru_cache(maxsize=1)
def create_root_agent() -> SequentialAgent:
    """
    Creates and returns the root sequential agent that orchestrates Profile and Eligibility Agents.

    Returns:
        SequentialAgent: The configured root agent.
    """
    return SequentialAgent(
        name="CustomerProductSequential",
        sub_agents=[profile_agent, eligibility_agent],
        description="Profile → Eligibility (retrieve + decide).",
    )


root_agent = create_root_agent()


def require_ids_before_run(callback_context: CallbackContext):
    """
    Requires customer_id and product_id before running the agent.

    Args:
        callback_context: Callback context containing the state.

    Returns:
        types.Content or None: Error message if IDs are missing, None otherwise.

    Raises:
        InputValidationError: If required IDs are missing from the state.
    """
    state = callback_context.state
    missing = [k for k in ("customer_id", "product_id") if k not in state]
    if missing:
        error_msg = (
            "Provide required inputs before running: "
            + ", ".join(missing)
            + ". Add them in the State panel (e.g., customer_id=1, product_id='CARD-BAS-001') and run again."
        )
        error_content = types.Content(
            role="assistant",
            parts=[types.Part(text=error_msg)],
        )

        raise InputValidationError(error_msg)

    return None


# Bind callback to the root agent
root_agent.before_agent_callback = require_ids_before_run

__all__ = ["root_agent"]
