"""
Pydantic models for API request/response validation.
Defines the contract between frontend and backend.

v2: Added score_breakdown, risk_flags, rag_rules_used, decision_score.
    Expanded verdict enum to 6 tiers.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


# --- Enums ---

class RiskLevel(str, Enum):
    BEST = "BEST"
    GOOD = "GOOD"
    CONSIDER = "CONSIDER"
    RISKY = "RISKY"
    BAD = "BAD"
    VERY_BAD = "VERY BAD"


class RiskAppetite(str, Enum):
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"


class LoanType(str, Enum):
    HOME = "home"
    PERSONAL = "personal"
    CAR = "car"
    EDUCATION = "education"
    BUSINESS = "business"
    OTHER = "other"


# --- Request Models ---

class UserProfile(BaseModel):
    monthly_income: Optional[float] = Field(None, description="Monthly income in INR")
    risk_appetite: RiskAppetite = Field(RiskAppetite.MODERATE, description="Risk tolerance level")
    existing_emis: Optional[float] = Field(0, description="Total existing monthly EMI obligations")
    age: Optional[int] = Field(None, description="User age for tenure recommendations")


class QueryRequest(BaseModel):
    query: str = Field(..., description="Financial query in natural language")
    user_profile: Optional[UserProfile] = None


class AnalyzeRequest(BaseModel):
    loan_amount: float = Field(..., description="Loan principal in INR")
    interest_rate: float = Field(..., description="Annual interest rate as percentage")
    tenure_years: int = Field(..., description="Loan tenure in years")
    loan_type: LoanType = Field(LoanType.OTHER, description="Type of loan")
    user_profile: Optional[UserProfile] = None


class WhatIfRequest(BaseModel):
    loan_amount: float
    interest_rate: float
    tenure_years: int
    loan_type: LoanType = LoanType.OTHER
    # What-if variations
    alternate_rates: Optional[List[float]] = Field(None, description="Alternative interest rates to compare")
    alternate_tenures: Optional[List[int]] = Field(None, description="Alternative tenures to compare")
    user_profile: Optional[UserProfile] = None


# --- Response Models ---

class EMIDetails(BaseModel):
    monthly_emi: float
    total_interest: float
    total_payment: float
    principal: float
    interest_rate: float
    tenure_years: int
    tenure_months: int


class AffordabilityDetails(BaseModel):
    affordability_ratio: float
    emi_to_income_percent: float
    remaining_income: float
    is_affordable: bool
    existing_emi_burden: float = 0
    total_emi_burden: float = 0


class YearlyBreakdown(BaseModel):
    year: int
    total_emi: float
    principal_paid: float
    interest_paid: float
    remaining_balance: float


class AlternativeSuggestion(BaseModel):
    description: str
    emi: float
    total_interest: float
    total_payment: float
    savings_vs_original: float
    tenure_years: Optional[int] = None
    interest_rate: Optional[float] = None


class WhatIfScenario(BaseModel):
    label: str
    emi: float
    total_interest: float
    total_payment: float
    interest_rate: float
    tenure_years: int


class RAGRuleUsed(BaseModel):
    matched_rule: str
    rule_weight: float
    explanation: str
    impact: str = "neutral"
    score_effect: float = 0.0
    category: Optional[str] = None


class ScoreComponent(BaseModel):
    score: float
    max: float
    reason: str


class QueryResponse(BaseModel):
    # Decision
    decision: RiskLevel
    confidence: float = Field(..., ge=0, le=1)

    # Score (0-100)
    decision_score: Optional[float] = None
    score_breakdown: Optional[Dict[str, Any]] = None

    # Risk flags
    risk_flags: List[str] = []

    # RAG rules applied
    rag_rules_used: List[Any] = []

    # Core financials
    emi_details: Optional[EMIDetails] = None
    affordability: Optional[AffordabilityDetails] = None

    # Breakdown
    yearly_breakdown: Optional[List[YearlyBreakdown]] = None

    # Reasoning
    reasoning: str
    explanation: str
    key_factors: List[str]

    # Alternatives
    alternatives: List[AlternativeSuggestion] = []

    # RAG context
    relevant_rules: List[str] = []

    # What-if
    what_if_scenarios: List[WhatIfScenario] = []

    # Metadata
    query_understood: str
    loan_type: Optional[str] = None
    cached: bool = False


class HealthResponse(BaseModel):
    status: str
    rag_ready: bool
    knowledge_base_entries: int
    cache_size: int
    version: str = "2.0.0"
