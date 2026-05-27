"""
Decision engine: the brain of the financial advisor.
Orchestrates query parsing, RAG retrieval, financial calculations,
and LLM reasoning to produce a complete recommendation.

v2: Weighted scoring (0-100), 6-tier verdicts, RAG rules directly influence score.
"""

from typing import Dict, List, Optional, Any
from app.services.financial_calculator import FinancialCalculator
from app.services.query_parser import QueryParser
from app.services.rag_pipeline import RAGPipeline
from app.services.llm_service import LLMService
from app.utils.logger import get_logger

logger = get_logger("decision_engine")


class DecisionEngine:
    """
    Coordinates all services to process a query end-to-end:
    parse -> calculate -> retrieve -> score -> decide

    Scoring weights (0-100):
      EMI/Income ratio:        35%
      Total interest burden:   20%
      Rate competitiveness:    15%
      Tenure risk:             10%
      RAG rule relevance:      20%
    """

    # Benchmark interest rates by loan type
    BENCHMARK_RATES = {
        "home": {"low": 7.5, "mid": 8.5, "high": 9.5, "very_high": 11.0},
        "personal": {"low": 10.5, "mid": 12.0, "high": 14.0, "very_high": 18.0},
        "car": {"low": 7.5, "mid": 9.0, "high": 11.0, "very_high": 14.0},
        "education": {"low": 8.0, "mid": 10.0, "high": 12.0, "very_high": 15.0},
        "business": {"low": 10.0, "mid": 13.0, "high": 15.0, "very_high": 18.0},
        "other": {"low": 9.0, "mid": 12.0, "high": 14.0, "very_high": 18.0},
    }

    # Verdict mapping: score -> (label, tagline)
    VERDICT_MAP = [
        (90, "BEST",     "Go for it!"),
        (75, "GOOD",     "Strong option"),
        (60, "CONSIDER", "Better alternatives may exist"),
        (40, "RISKY",    "Reconsider this decision"),
        (20, "BAD",      "Financially stressful"),
        (0,  "VERY BAD", "Avoid this loan"),
    ]

    def __init__(self, rag_pipeline: RAGPipeline):
        self.calculator = FinancialCalculator()
        self.parser = QueryParser()
        self.rag = rag_pipeline
        self.llm = LLMService()

    # ------------------------------------------------------------------
    #  Public API
    # ------------------------------------------------------------------

    def process_query(
        self,
        query: str,
        user_profile: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """
        Process a natural language financial query and return
        a complete analysis with decision, reasoning, and alternatives.
        """
        logger.info(f"Processing query: {query[:80]}...")

        # 1. Parse the query
        parsed = self.parser.parse(query)
        query_summary = self.parser.build_query_summary(parsed)

        # Apply user profile data: profile values take priority (user explicitly set them)
        if user_profile:
            if user_profile.get("monthly_income"):
                parsed["monthly_income"] = user_profile["monthly_income"]

        # Check if we have enough data to analyze
        if not parsed["loan_amount"]:
            return self._incomplete_query_response(parsed, query_summary)

        # Fill in reasonable defaults
        parsed = self._apply_defaults(parsed)

        return self._run_analysis(parsed, query_summary, query, user_profile)

    def process_structured(
        self,
        loan_amount: float,
        interest_rate: float,
        tenure_years: int,
        loan_type: str = "other",
        user_profile: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """Process a structured (form-based) request instead of free text."""
        synthetic_query = (
            f"{loan_type} loan of {loan_amount/100_000:.1f} lakhs "
            f"at {interest_rate}% for {tenure_years} years"
        )

        parsed = {
            "loan_amount": loan_amount,
            "interest_rate": interest_rate,
            "tenure_years": tenure_years,
            "monthly_income": user_profile.get("monthly_income") if user_profile else None,
            "loan_type": loan_type,
            "raw_query": synthetic_query,
        }

        query_summary = self.parser.build_query_summary(parsed)
        return self._run_analysis(parsed, query_summary, synthetic_query, user_profile)

    # ------------------------------------------------------------------
    #  Core analysis pipeline
    # ------------------------------------------------------------------

    def _run_analysis(
        self,
        parsed: Dict,
        query_summary: str,
        raw_query: str,
        user_profile: Optional[Dict],
    ) -> Dict[str, Any]:
        """Shared analysis pipeline for both query and structured modes."""
        loan_amount = parsed["loan_amount"]
        rate = parsed["interest_rate"]
        tenure = parsed["tenure_years"]
        income = parsed.get("monthly_income")
        loan_type = parsed.get("loan_type", "other")

        # 1. Calculate EMI and financials
        emi = self.calculator.calculate_emi(loan_amount, rate, tenure)
        total_interest = self.calculator.calculate_total_interest(loan_amount, emi, tenure)
        total_payment = self.calculator.calculate_total_payment(emi, tenure)

        emi_details = {
            "monthly_emi": emi,
            "total_interest": total_interest,
            "total_payment": total_payment,
            "principal": loan_amount,
            "interest_rate": rate,
            "tenure_years": tenure,
            "tenure_months": tenure * 12,
        }

        # 2. Affordability assessment
        affordability = None
        if income:
            existing_emis = 0
            if user_profile and user_profile.get("existing_emis"):
                existing_emis = user_profile["existing_emis"]
            affordability = self.calculator.assess_affordability(emi, income, existing_emis)

        # 3. RAG retrieval - structured rules with scoring impact
        loan_params = {
            "loan_amount": loan_amount,
            "interest_rate": rate,
            "tenure_years": tenure,
            "monthly_income": income or 0,
            "loan_type": loan_type,
            "emi": emi,
        }

        rag_structured_rules = []
        relevant_rules_text = []
        rag_context = ""

        if self.rag.is_ready:
            rag_structured_rules = self.rag.get_structured_rules(raw_query, loan_params)
            relevant_rules_text = self.rag.get_relevant_rules(raw_query)
            rag_context = self.rag.get_relevant_context(raw_query)

        # 4. Weighted scoring decision
        decision_result = self._score_decision(
            parsed, emi_details, affordability, rag_structured_rules, user_profile
        )

        # 5. Generate reasoning via LLM (or rule-based)
        reasoning_result = self.llm.generate_reasoning(
            parsed, emi_details, affordability, rag_context, relevant_rules_text, decision_result["verdict"]
        )

        # 6. Alternatives
        alternatives = self.calculator.generate_alternatives(loan_amount, rate, tenure)

        # 7. Yearly breakdown
        yearly = self.calculator.yearly_breakdown(loan_amount, rate, tenure)

        # 8. What-if analysis
        what_if = self.calculator.what_if_analysis(loan_amount, rate, tenure)

        return {
            "decision": decision_result["verdict"],
            "confidence": decision_result["confidence"],
            "decision_score": decision_result["score"],
            "score_breakdown": decision_result["score_breakdown"],
            "risk_flags": decision_result["risk_flags"],
            "rag_rules_used": rag_structured_rules[:6],
            "emi_details": emi_details,
            "affordability": affordability,
            "yearly_breakdown": yearly,
            "reasoning": reasoning_result["reasoning"],
            "explanation": reasoning_result["explanation"],
            "key_factors": decision_result["key_factors"],
            "alternatives": alternatives,
            "relevant_rules": relevant_rules_text[:6],
            "what_if_scenarios": what_if,
            "query_understood": query_summary,
            "loan_type": loan_type,
            "cached": False,
        }

    # ------------------------------------------------------------------
    #  Weighted scoring system (0-100)
    # ------------------------------------------------------------------

    def _score_decision(
        self,
        parsed: Dict,
        emi_details: Dict,
        affordability: Optional[Dict],
        rag_rules: List[Dict],
        user_profile: Optional[Dict],
    ) -> Dict[str, Any]:
        """
        Multi-factor weighted scoring (0–100).

        Weights:
          EMI/Income ratio:        35 points
          Total interest burden:   20 points
          Rate competitiveness:    15 points
          Tenure risk:             10 points
          RAG rule relevance:      20 points

        Returns dict with verdict, confidence, score, score_breakdown, risk_flags, key_factors.
        """
        breakdown = {}
        factors = []
        risk_flags = []

        # ============================================================
        # Component 1: EMI/Income Ratio (max 35 pts)
        # ============================================================
        emi_score = 17.5  # Default neutral when no income data
        emi_reason = "Income not provided, unable to fully assess affordability"

        if affordability:
            ratio = affordability["affordability_ratio"]
            ratio_pct = ratio * 100

            if ratio_pct <= 20:
                emi_score = 35.0
                emi_reason = f"EMI is only {ratio_pct:.0f}% of income. Very comfortable."
            elif ratio_pct <= 30:
                emi_score = 30.0
                emi_reason = f"EMI is {ratio_pct:.0f}% of income, well within safe limits (<30%)."
            elif ratio_pct <= 35:
                emi_score = 22.0
                emi_reason = f"EMI is {ratio_pct:.0f}% of income, approaching the upper comfort zone."
            elif ratio_pct <= 40:
                emi_score = 15.0
                emi_reason = f"EMI consumes {ratio_pct:.0f}% of income. Above recommended 30% threshold."
                risk_flags.append(f"EMI/Income ratio is {ratio_pct:.0f}%, exceeding recommended 30% limit")
            elif ratio_pct <= 50:
                emi_score = 8.0
                emi_reason = f"EMI takes {ratio_pct:.0f}% of income. Financially stressful."
                risk_flags.append(f"EMI/Income ratio at {ratio_pct:.0f}% is dangerously high")
            else:
                emi_score = 2.0
                emi_reason = f"EMI is {ratio_pct:.0f}% of income. Unsustainable."
                risk_flags.append(f"EMI/Income ratio of {ratio_pct:.0f}% exceeds 50%. Loan is unaffordable.")

            remaining = affordability.get("remaining_income", 0)
            if remaining < 15000 and remaining > 0:
                emi_score = max(0, emi_score - 5)
                risk_flags.append(f"Only \u20b9{remaining:,.0f} left after EMI. Insufficient for living expenses.")
            elif remaining < 25000 and remaining > 0:
                emi_score = max(0, emi_score - 2)

            factors.append(f"EMI/Income: {ratio_pct:.1f}% ({emi_reason})")
        else:
            factors.append(emi_reason)
            risk_flags.append("Monthly income not provided. Affordability could not be verified.")

        breakdown["emi_to_income"] = {"score": round(emi_score, 1), "max": 35, "reason": emi_reason}

        # ============================================================
        # Component 2: Total Interest Burden (max 20 pts)
        # ============================================================
        principal = emi_details["principal"]
        total_interest = emi_details["total_interest"]
        interest_ratio = total_interest / principal if principal > 0 else 0

        if interest_ratio <= 0.15:
            interest_score = 20.0
            interest_reason = f"Total interest is just {interest_ratio*100:.0f}% of principal. Excellent."
        elif interest_ratio <= 0.30:
            interest_score = 17.0
            interest_reason = f"Interest cost is {interest_ratio*100:.0f}% of loan amount. Very reasonable."
        elif interest_ratio <= 0.50:
            interest_score = 14.0
            interest_reason = f"Interest is {interest_ratio*100:.0f}% of principal. Moderate."
        elif interest_ratio <= 0.75:
            interest_score = 10.0
            interest_reason = f"Interest equals {interest_ratio*100:.0f}% of loan. Above average."
        elif interest_ratio <= 1.0:
            interest_score = 5.0
            interest_reason = f"Interest is {interest_ratio*100:.0f}% of principal. Very heavy burden."
            risk_flags.append(f"Total interest (\u20b9{total_interest/100_000:.1f}L) is {interest_ratio*100:.0f}% of the loan amount")
        else:
            interest_score = 1.0
            interest_reason = f"Interest ({interest_ratio*100:.0f}%) exceeds the loan amount itself."
            risk_flags.append(f"Total interest (\u20b9{total_interest/100_000:.1f}L) EXCEEDS the principal. You pay more than double.")

        factors.append(f"Interest burden: {interest_ratio*100:.0f}% of principal ({interest_reason})")
        breakdown["interest_burden"] = {"score": round(interest_score, 1), "max": 20, "reason": interest_reason}

        # ============================================================
        # Component 3: Rate Competitiveness (max 15 pts)
        # ============================================================
        loan_type = parsed.get("loan_type", "other")
        rate = emi_details["interest_rate"]
        benchmarks = self.BENCHMARK_RATES.get(loan_type, self.BENCHMARK_RATES["other"])

        if rate <= benchmarks["low"]:
            rate_score = 15.0
            rate_reason = f"Rate of {rate}% is excellent for {loan_type} loans (benchmark: {benchmarks['mid']}%)."
        elif rate <= benchmarks["mid"]:
            rate_score = 13.0
            rate_reason = f"Rate of {rate}% is competitive for {loan_type} loans."
        elif rate <= benchmarks["high"]:
            rate_score = 9.0
            rate_reason = f"Rate of {rate}% is slightly above average for {loan_type} loans ({benchmarks['mid']}% typical)."
        elif rate <= benchmarks["very_high"]:
            rate_score = 4.0
            rate_reason = f"Rate of {rate}% is high for {loan_type} loans. Negotiate or shop around."
            risk_flags.append(f"Interest rate {rate}% is above the {benchmarks['high']}% upper threshold for {loan_type} loans")
        else:
            rate_score = 1.0
            rate_reason = f"Rate of {rate}% is extremely high for any loan type."
            risk_flags.append(f"Interest rate of {rate}% is predatory. Typical {loan_type} loan rates are {benchmarks['low']}-{benchmarks['high']}%.")

        factors.append(f"Rate: {rate}% ({rate_reason})")
        breakdown["rate_competitiveness"] = {"score": round(rate_score, 1), "max": 15, "reason": rate_reason}

        # ============================================================
        # Component 4: Tenure Risk (max 10 pts)
        # ============================================================
        tenure = emi_details["tenure_years"]

        if tenure <= 3:
            tenure_score = 10.0
            tenure_reason = f"Short tenure ({tenure} yrs) minimizes interest cost."
        elif tenure <= 7:
            tenure_score = 9.0
            tenure_reason = f"Tenure of {tenure} years is balanced."
        elif tenure <= 10:
            tenure_score = 7.5
            tenure_reason = f"Tenure of {tenure} years is moderate."
        elif tenure <= 15:
            tenure_score = 5.5
            tenure_reason = f"Tenure of {tenure} years increases total interest significantly."
        elif tenure <= 20:
            tenure_score = 3.0
            tenure_reason = f"Long tenure ({tenure} yrs). Interest compounds heavily."
            risk_flags.append(f"Tenure of {tenure} years means you pay interest for a very long time")
        elif tenure <= 25:
            tenure_score = 1.5
            tenure_reason = f"Very long tenure ({tenure} yrs). Total cost nearly doubles."
            risk_flags.append(f"Tenure of {tenure} years will roughly double the total cost of the loan")
        else:
            tenure_score = 0.5
            tenure_reason = f"Extreme tenure ({tenure} yrs). Total interest may exceed principal."
            risk_flags.append(f"Tenure of {tenure} years is extremely long. Total interest will likely exceed the loan amount itself.")

        factors.append(f"Tenure: {tenure} years ({tenure_reason})")
        breakdown["tenure_risk"] = {"score": round(tenure_score, 1), "max": 10, "reason": tenure_reason}

        # ============================================================
        # Component 5: RAG Rule Score (max 20 pts)
        # ============================================================
        rag_score = 10.0  # Default neutral
        rag_reason = "No matching rules in knowledge base."

        if rag_rules:
            # Sum up the score effects from structured RAG rules
            total_rag_effect = sum(r.get("score_effect", 0) for r in rag_rules)
            positive_rules = [r for r in rag_rules if r.get("impact") == "positive"]
            negative_rules = [r for r in rag_rules if r.get("impact") == "negative"]

            # Clamp effect to [-8, +6] to prevent RAG from dominating
            clamped_effect = max(-8, min(6, total_rag_effect))

            # Map: -8 -> 2, 0 -> 10, +6 -> 16
            rag_score = max(0, min(20, 10 + clamped_effect))

            if len(negative_rules) > len(positive_rules):
                rag_reason = f"{len(negative_rules)} knowledge base rules flag concerns. Score effect: {clamped_effect:+.1f} pts."
            elif len(negative_rules) > 0:
                rag_reason = f"Mixed signals: {len(positive_rules)} favorable, {len(negative_rules)} concerning rules. Net: {clamped_effect:+.1f} pts."
            elif len(positive_rules) > 0:
                rag_reason = f"{len(positive_rules)} favorable rules found. Score effect: {clamped_effect:+.1f} pts."
            else:
                rag_reason = f"Knowledge base rules are neutral. {len(rag_rules)} rules matched."

            # Add negative RAG rules to risk flags
            for r in negative_rules[:3]:
                risk_flags.append(f"Knowledge base: {r.get('explanation', r.get('matched_rule', ''))}")

        factors.append(f"RAG analysis: {rag_reason}")
        breakdown["rag_rule_score"] = {"score": round(rag_score, 1), "max": 20, "reason": rag_reason}

        # ============================================================
        # Risk appetite adjustment (small shift, not a component)
        # ============================================================
        appetite_adjustment = 0
        if user_profile and user_profile.get("risk_appetite"):
            appetite = user_profile["risk_appetite"]
            if appetite == "conservative":
                appetite_adjustment = -3
                factors.append("Conservative risk profile: stricter scoring applied (-3 pts)")
            elif appetite == "aggressive":
                appetite_adjustment = +3
                factors.append("Aggressive risk profile: more lenient scoring (+3 pts)")

        # ============================================================
        # Cross-factor penalties (catches edge cases where individual
        # scores look okay but the combination is terrible)
        # ============================================================
        cross_penalty = 0

        # Penalty: interest exceeds principal (paying more than double)
        if interest_ratio > 1.5:
            cross_penalty += 15
            factors.append(f"SEVERE: Total interest is {interest_ratio*100:.0f}% of principal. You pay {interest_ratio+1:.1f}x the borrowed amount.")
        elif interest_ratio > 1.0:
            cross_penalty += 10
            factors.append(f"WARNING: Total interest exceeds the loan amount. You pay {interest_ratio+1:.1f}x what you borrowed.")
        elif interest_ratio > 0.8:
            cross_penalty += 4
            factors.append(f"CAUTION: Interest cost is {interest_ratio*100:.0f}% of principal, nearing the loan amount itself.")

        # Penalty: long tenure + high interest rate combination
        if tenure > 20 and rate > 10:
            cross_penalty += 7
            factors.append(f"Long tenure ({tenure}yr) combined with high rate ({rate}%) compounds the total cost dramatically.")
        elif tenure > 20:
            cross_penalty += 4
            factors.append(f"Very long tenure ({tenure}yr) significantly increases total cost even at moderate rates.")
        elif tenure > 15 and rate > 12:
            cross_penalty += 4

        # ============================================================
        # Final score calculation
        # ============================================================
        raw_score = emi_score + interest_score + rate_score + tenure_score + rag_score + appetite_adjustment - cross_penalty
        final_score = max(0, min(100, round(raw_score, 1)))

        # Map score to verdict
        verdict = "VERY BAD"
        for threshold, label, _ in self.VERDICT_MAP:
            if final_score >= threshold:
                verdict = label
                break

        # Confidence based on data completeness and score spread
        confidence = 0.65
        if affordability:
            confidence += 0.15
        if rag_rules:
            confidence += 0.10
        if user_profile:
            confidence += 0.05
        # Higher confidence when score is more extreme (clear decision)
        if final_score > 85 or final_score < 25:
            confidence += 0.05
        confidence = min(0.95, round(confidence, 2))

        logger.info(f"Decision score: {final_score}/100 -> {verdict} (confidence: {confidence})")

        return {
            "verdict": verdict,
            "confidence": confidence,
            "score": final_score,
            "score_breakdown": breakdown,
            "risk_flags": risk_flags,
            "key_factors": factors,
        }

    # ------------------------------------------------------------------
    #  Helpers
    # ------------------------------------------------------------------

    def _apply_defaults(self, parsed: Dict) -> Dict:
        """Fill in missing values with reasonable defaults based on loan type."""
        loan_type = parsed.get("loan_type", "other")

        if not parsed.get("interest_rate"):
            defaults = {
                "home": 8.5, "personal": 12.0, "car": 9.0,
                "education": 10.0, "business": 13.0, "other": 10.0,
            }
            parsed["interest_rate"] = defaults.get(loan_type, 10.0)
            logger.info(f"Defaulted interest rate to {parsed['interest_rate']}% for {loan_type} loan")

        if not parsed.get("tenure_years"):
            defaults = {
                "home": 15, "personal": 5, "car": 5,
                "education": 7, "business": 7, "other": 5,
            }
            parsed["tenure_years"] = defaults.get(loan_type, 5)
            logger.info(f"Defaulted tenure to {parsed['tenure_years']} years")

        return parsed

    def _incomplete_query_response(self, parsed: Dict, query_summary: str) -> Dict:
        """Return a helpful response when we can't extract loan details."""
        return {
            "decision": "CONSIDER",
            "confidence": 0.3,
            "decision_score": None,
            "score_breakdown": None,
            "risk_flags": ["Could not extract loan details from query"],
            "rag_rules_used": [],
            "emi_details": None,
            "affordability": None,
            "yearly_breakdown": None,
            "reasoning": (
                "We could not find enough details in your query to run a full analysis. "
                "Try including the loan amount (in lakhs or as a number), "
                "interest rate (as a percentage), and tenure (in years). "
                "For example: 'Should I take a 20 lakh home loan at 8.5% for 15 years?'"
            ),
            "explanation": (
                "A complete analysis needs at least the loan amount, interest rate, and tenure. "
                "If you also share your monthly income, we can assess how affordable the EMI is."
            ),
            "key_factors": [
                "Loan amount not detected in query",
                "Try phrasing like: '15 lakh loan at 9% for 10 years'",
            ],
            "alternatives": [],
            "relevant_rules": [],
            "what_if_scenarios": [],
            "query_understood": query_summary or "Could not understand the query",
            "loan_type": parsed.get("loan_type"),
            "cached": False,
        }
