"""
This module defines the Profile Agent which fetches
and normalizes customer profiles.
"""

from typing import Optional
from google.adk.agents import LlmAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmResponse
from google.genai import types
from functools import lru_cache

from .config import get_settings
from .schema import ProfileAgentOutput
from .tools import get_toolset
from .prompts import PROFILE_AGENT_INSTRUCTIONS, REQUIRED_PROFILE_FIELDS
from .errors import AgentError, ProfileAgentError, SchemaValidationError


@lru_cache(maxsize=1)
def create_profile_agent() -> LlmAgent:
    """
    Creates and returns the Profile Agent.

    Returns:
        LlmAgent: The configured Profile Agent.
    """
    settings = get_settings()
    return LlmAgent(
        name="ProfileAgent",
        model=settings.GEMINI_MODEL,
        description="Fetches + normalizes profile via MCP.",
        instruction=PROFILE_AGENT_INSTRUCTIONS,
        tools=get_toolset(),
        output_schema=ProfileAgentOutput,
        output_key="profile_agent_output",
    )


profile_agent = create_profile_agent()


def profile_agent_after_model(
    callback_context: CallbackContext, llm_response: LlmResponse
):
    """
    Validate Profile Agent's JSON output.

    If the output is invalid or missing required fields, records fatal_error in state.

    Args:
        callback_context: Callback context containing the state.
        llm_response: Response from the LLM.

    Returns:
        None: The LLM response is never modified.
    """
    parts = llm_response.content.parts or []
    # Collect text parts (ignore tool calls)
    text_candidates = [
        getattr(p, "text", None) for p in parts if getattr(p, "text", None)
    ]

    if not text_candidates:
        return None

    txt = text_candidates[-1].strip()

    # Must be raw JSON to validate
    if not (txt.startswith("{") and txt.endswith("}")):
        callback_context.state["fatal_error"] = "Profile Agent output is not raw JSON."
        return None

    # Parse/validate against schema
    try:
        aout = ProfileAgentOutput.model_validate_json(txt)
    except ValueError as e:
        error_msg = f"Profile Agent output validation error: {str(e)}"
        callback_context.state["fatal_error"] = error_msg
        raise SchemaValidationError(error_msg)
    except TypeError as e:
        error_msg = f"Profile Agent output type error: {str(e)}"
        callback_context.state["fatal_error"] = error_msg
        raise SchemaValidationError(error_msg)
    except Exception as e:
        error_msg = f"Unexpected error validating Profile Agent output: {str(e)}"
        callback_context.state["fatal_error"] = error_msg
        raise ProfileAgentError(error_msg)

    data = aout.model_dump()
    profile = data.get("profile", {}) or {}

    missing_or_null = [f for f in REQUIRED_PROFILE_FIELDS if profile.get(f) is None]
    if missing_or_null:
        error_msg = "Profile is missing required field(s): " + ", ".join(missing_or_null)
        callback_context.state["fatal_error"] = error_msg
        raise ProfileAgentError(error_msg)
    return None


# Bind callback to the agent
profile_agent.after_model_callback = profile_agent_after_model
