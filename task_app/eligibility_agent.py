"""
This module defines the Eligibility Agent which evaluates customer
eligibility for products.
"""

from typing import List, Dict, Any, Optional
from google.adk.agents import LlmAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmResponse, LlmRequest
from google.genai import types
from functools import lru_cache

from .config import get_settings
from .schema import DecisionOutput
from .qdrant_module import qdrant_retrieve
from .prompts import ELIGIBILITY_AGENT_INSTRUCTIONS
from .errors import AgentError, EligibilityAgentError


@lru_cache(maxsize=1)
def create_eligibility_agent() -> LlmAgent:
    """
    Creates and returns the Eligibility Agent.

    Returns:
        LlmAgent: The configured Eligibility Agent.
    """
    settings = get_settings()
    return LlmAgent(
        name="EligibilityAgent",
        model=settings.GEMINI_MODEL,
        description="Retrieves product rules (Qdrant) then produces DecisionOutput.",
        instruction=ELIGIBILITY_AGENT_INSTRUCTIONS,
        tools=[qdrant_retrieve],
        output_schema=DecisionOutput,
        output_key="eligibility_agent_output",
    )


eligibility_agent = create_eligibility_agent()


def stop_if_fatal(callback_context: CallbackContext):
    """
    Stops workflow if a fatal error was recorded.

    Args:
        callback_context: Callback context containing the state.

    Returns:
        types.Content or None: Error message if there's a fatal error, None otherwise.
        
    Raises:
        EligibilityAgentError: If a fatal error is detected in the state.
    """
    err = callback_context.state.get("fatal_error")
    if err:
        error_content = types.Content(
            role="assistant",
            parts=[types.Part(text=f"Stopping workflow: {err}")],
        )
        # Also raise an exception so it can be caught and handled properly
        raise EligibilityAgentError(f"Workflow stopped: {err}")
    return None


def eligibility_agent_before_model(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> Optional[LlmResponse]:
    """
    Performs deterministic pre-checks before Eligibility Agent runs.

    If restrictions are found (restricted country or low credit score),
    records them in state['hard_decline'] for the model to use.

    Args:
        callback_context: Callback context containing the state.
        llm_request: Request to the LLM.

    Returns:
        None: The LLM request is never short-circuited.
    """
    st = callback_context.state or {}
    a_out = st.get("profile_agent_output") or {}
    profile = a_out.get("profile") or {}

    rules = (
        (st.get("product_rules") or {})
        if isinstance(st.get("product_rules"), dict)
        else {}
    )
    regs = (
        (rules.get("regulatory_constraints") or {}) if isinstance(rules, dict) else {}
    )

    min_cs = rules.get("min_credit_score")
    restricted = set(regs.get("restricted_countries") or [])

    country = profile.get("country")
    cs = profile.get("credit_score")

    checks: List[Dict[str, Any]] = []

    if country and country in restricted:
        checks.append(
            {
                "policy": "restricted_country_block",
                "reason": f"Country {country} is restricted",
                "actual": country,
                "threshold": sorted(list(restricted)),
            }
        )

    if isinstance(min_cs, int) and isinstance(cs, int) and cs < min_cs:
        checks.append(
            {
                "policy": "min_credit_score",
                "reason": f"{cs} < {min_cs}",
                "actual": cs,
                "threshold": min_cs,
            }
        )

    if checks:
        st["hard_decline"] = {"checks": checks}

    return None


eligibility_agent.before_agent_callback = stop_if_fatal
eligibility_agent.before_model_callback = eligibility_agent_before_model
