"""
This module defines the data models used by the agents.
"""

from typing import List, Literal, Optional, Any
from pydantic import BaseModel, Field

DecisionType = Literal["Approved", "Declined", "Manual Review"]


# Profile models
class Profile(BaseModel):
    """Customer profile data model."""

    customer_id: int
    age: int
    country: str
    kyc_verified: bool
    credit_score: int
    income_bracket: str
    existing_products: List[str]
    risk_flags: List[str]
    last_12mo_spend: float
    customer_segment: str


# Common models
class KV(BaseModel):
    """Key-value pair for tool arguments."""

    key: str
    value: str


# ProfileAgent models
class ProfileToolCall(BaseModel):
    """Tool call record for Profile Agent."""

    name: str
    args: List[KV] = Field(default_factory=list)
    timestamp_iso: str


class Imputation(BaseModel):
    """Record of field imputation when data is missing."""

    field: str
    default_value: Any
    reason: Optional[str] = None


class ProfileTrace(BaseModel):
    """Trace data for Profile Agent execution."""

    tool_calls: List[ProfileToolCall] = Field(default_factory=list)
    imputations: List[Imputation] = Field(default_factory=list)
    notes: Optional[str] = None


class ProfileAgentOutput(BaseModel):
    """Output schema for Profile Agent."""

    profile: Profile
    trace: ProfileTrace


# EligibilityAgent models
class RetrievedDoc(BaseModel):
    """Document retrieved from vector search."""

    doc_id: Optional[str] = None
    source: Optional[str] = None
    score: Optional[float] = None
    snippet: Optional[str] = None


class PolicyCheck(BaseModel):
    """Record of a policy compliance check."""

    name: str
    passed: bool
    threshold: Optional[str] = None
    actual: Optional[str] = None
    rationale: Optional[str] = None


class EligibilityToolCall(BaseModel):
    """Tool call record for Eligibility Agent."""

    name: str
    args: List[KV] = Field(default_factory=list)
    timestamp_iso: Optional[str] = None


class DecisionTrace(BaseModel):
    """Trace data for Eligibility Agent decision process."""

    input_profile: Profile
    product_id: str
    retrieved: List[RetrievedDoc] = Field(default_factory=list)
    policy_checks: List[PolicyCheck] = Field(default_factory=list)
    tool_calls: List[EligibilityToolCall] = Field(default_factory=list)
    confidence: Optional[float] = None
    notes: Optional[str] = None


class DecisionOutput(BaseModel):
    """Output schema for Eligibility Agent."""

    decision: DecisionType
    explanation: str
    trace: DecisionTrace
