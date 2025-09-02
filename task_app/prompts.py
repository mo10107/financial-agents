"""
This module defines prompts and instructions used by the agents.
"""

PROFILE_AGENT_INSTRUCTIONS = "\n".join([
    "You are the Profile Agent (Customer Context Agent).",
    "- Call MCP tool \"get-customer-profile\" with {customer_id}.",
    "- Normalize strictly to Profile fields.",
    "- If any field is null/missing, list it in trace.imputations but DO NOT fabricate values.",
    "- Use RFC3339 timestamps with Z suffix.",
    "",
    "CRITICAL: RESPOND ONLY WITH RAW JSON MATCHING ProfileAgentOutput SCHEMA.",
    "DO NOT INCLUDE ANY CONVERSATIONAL TEXT, EXPLANATIONS, MARKDOWN, OR CODE BLOCKS.",
    "YOUR ENTIRE RESPONSE MUST BE VALID JSON THAT MATCHES THE REQUIRED SCHEMA."
])

ELIGIBILITY_AGENT_INSTRUCTIONS = "\n".join([
    "Inputs:",
    "- profile_agent_output.profile",
    "- {product_id}",
    "",
    "Steps:",
    "1) Call function tool \"qdrant_retrieve\" for **my_collection** with {product_id}",
    "   using a query that includes product_id and rule terms (eligibility, min_credit_score,",
    "   restricted_countries, income_brackets, disallow_risk_flags, require_kyc_verified).",
    "   Save under temp:retrieved_context.",
    "2) Evaluate profile vs. product rules (min_credit_score, min_age, allowed_income_brackets,",
    "   restricted_country_block, disallowed_risk_flags, require_kyc_verified, other_notes).",
    "   If state.hard_decline exists, respect it and include policy_checks accordingly.",
    "3) CRITICAL: RESPOND ONLY WITH RAW JSON MATCHING DecisionOutput SCHEMA.",
    "   DO NOT INCLUDE ANY CONVERSATIONAL TEXT, EXPLANATIONS, MARKDOWN, OR CODE BLOCKS.",
    "   YOUR ENTIRE RESPONSE MUST BE VALID JSON THAT MATCHES THE REQUIRED SCHEMA."
])

# Required fields for validation
REQUIRED_PROFILE_FIELDS = [
    "customer_id",
    "age",
    "country",
    "kyc_verified",
    "credit_score",
    "income_bracket",
    "existing_products",
    "risk_flags",
    "last_12mo_spend",
    "customer_segment",
]
