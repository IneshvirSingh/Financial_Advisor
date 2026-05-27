"""
API routes for the Financial Decision Assistant.
Provides /query (natural language), /analyze (structured), /what-if, and /health endpoints.
"""

from fastapi import APIRouter, HTTPException, Request
from app.models.schemas import (
    QueryRequest, AnalyzeRequest, WhatIfRequest,
    QueryResponse, HealthResponse,
    EMIDetails, AffordabilityDetails, YearlyBreakdown,
    AlternativeSuggestion, WhatIfScenario,
)
from app.utils.logger import get_logger

logger = get_logger("api")

router = APIRouter()


def get_engine(request: Request):
    """Retrieve the decision engine from app state."""
    return request.app.state.decision_engine


def get_cache(request: Request):
    """Retrieve the query cache from app state."""
    return request.app.state.cache


def _build_response(result: dict) -> QueryResponse:
    """Convert the raw engine result dict into a typed response model."""
    emi = None
    if result.get("emi_details"):
        emi = EMIDetails(**result["emi_details"])

    affordability = None
    if result.get("affordability"):
        affordability = AffordabilityDetails(**result["affordability"])

    yearly = None
    if result.get("yearly_breakdown"):
        yearly = [YearlyBreakdown(**y) for y in result["yearly_breakdown"]]

    alternatives = [
        AlternativeSuggestion(**a) for a in result.get("alternatives", [])
    ]

    what_if = [
        WhatIfScenario(**s) for s in result.get("what_if_scenarios", [])
    ]

    return QueryResponse(
        decision=result["decision"],
        confidence=result["confidence"],
        decision_score=result.get("decision_score"),
        score_breakdown=result.get("score_breakdown"),
        risk_flags=result.get("risk_flags", []),
        rag_rules_used=result.get("rag_rules_used", []),
        emi_details=emi,
        affordability=affordability,
        yearly_breakdown=yearly,
        reasoning=result["reasoning"],
        explanation=result["explanation"],
        key_factors=result["key_factors"],
        alternatives=alternatives,
        relevant_rules=result.get("relevant_rules", []),
        what_if_scenarios=what_if,
        query_understood=result["query_understood"],
        loan_type=result.get("loan_type"),
        cached=result.get("cached", False),
    )


@router.post("/query", response_model=QueryResponse)
async def process_query(request: Request, body: QueryRequest):
    """
    Process a natural language financial query.
    The system extracts loan parameters, retrieves relevant knowledge,
    runs calculations, and returns a full recommendation.
    """
    engine = get_engine(request)
    cache = get_cache(request)

    if not body.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    # Build user profile dict
    profile = None
    if body.user_profile:
        profile = body.user_profile.model_dump()

    # Check cache
    income = profile.get("monthly_income", 0) if profile else 0
    appetite = profile.get("risk_appetite", "") if profile else ""
    cached = cache.get(body.query, income, appetite)

    if cached:
        logger.info("Returning cached result")
        cached["cached"] = True
        return _build_response(cached)

    try:
        result = engine.process_query(body.query, user_profile=profile)

        # Store in cache
        cache.put(body.query, result, income, appetite)

        return _build_response(result)

    except Exception as e:
        logger.error(f"Query processing failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/analyze", response_model=QueryResponse)
async def analyze_loan(request: Request, body: AnalyzeRequest):
    """
    Analyze a structured loan request (form submission).
    Takes explicit loan parameters instead of parsing from text.
    """
    engine = get_engine(request)
    cache = get_cache(request)

    if body.loan_amount <= 0:
        raise HTTPException(status_code=400, detail="Loan amount must be positive")
    if body.interest_rate <= 0 or body.interest_rate > 50:
        raise HTTPException(status_code=400, detail="Interest rate should be between 0 and 50")
    if body.tenure_years < 1 or body.tenure_years > 30:
        raise HTTPException(status_code=400, detail="Tenure should be between 1 and 30 years")

    profile = None
    if body.user_profile:
        profile = body.user_profile.model_dump()

    # Cache key based on structured params
    cache_key = f"analyze:{body.loan_amount}:{body.interest_rate}:{body.tenure_years}:{body.loan_type}"
    income = profile.get("monthly_income", 0) if profile else 0
    appetite = profile.get("risk_appetite", "") if profile else ""
    cached = cache.get(cache_key, income, appetite)

    if cached:
        cached["cached"] = True
        return _build_response(cached)

    try:
        result = engine.process_structured(
            loan_amount=body.loan_amount,
            interest_rate=body.interest_rate,
            tenure_years=body.tenure_years,
            loan_type=body.loan_type.value,
            user_profile=profile,
        )

        cache.put(cache_key, result, income, appetite)
        return _build_response(result)

    except Exception as e:
        logger.error(f"Analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/what-if", response_model=QueryResponse)
async def what_if_analysis(request: Request, body: WhatIfRequest):
    """
    Run what-if analysis comparing multiple rate/tenure scenarios.
    """
    engine = get_engine(request)

    if body.loan_amount <= 0:
        raise HTTPException(status_code=400, detail="Loan amount must be positive")

    profile = None
    if body.user_profile:
        profile = body.user_profile.model_dump()

    try:
        # Get base analysis
        result = engine.process_structured(
            loan_amount=body.loan_amount,
            interest_rate=body.interest_rate,
            tenure_years=body.tenure_years,
            loan_type=body.loan_type.value,
            user_profile=profile,
        )

        # Override what-if with custom variations
        from app.services.financial_calculator import FinancialCalculator
        calc = FinancialCalculator()

        what_if = calc.what_if_analysis(
            body.loan_amount,
            body.interest_rate,
            body.tenure_years,
            alternate_rates=body.alternate_rates,
            alternate_tenures=body.alternate_tenures,
        )
        result["what_if_scenarios"] = what_if

        return _build_response(result)

    except Exception as e:
        logger.error(f"What-if analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"What-if analysis failed: {str(e)}")


@router.get("/health", response_model=HealthResponse)
async def health_check(request: Request):
    """Health check endpoint showing system readiness."""
    engine = get_engine(request)
    cache = get_cache(request)

    return HealthResponse(
        status="healthy",
        rag_ready=engine.rag.is_ready,
        knowledge_base_entries=engine.rag.entry_count,
        cache_size=cache.size,
    )
