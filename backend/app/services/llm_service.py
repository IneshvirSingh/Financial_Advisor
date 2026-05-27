"""
LLM service abstraction.
Supports OpenAI API when a key is available, and falls back to
a carefully crafted rule-based response generator otherwise.
The system is fully functional without any external API keys.
"""

from typing import Dict, List, Optional
from app.utils.logger import get_logger
from app.config import settings

logger = get_logger("llm_service")


class LLMService:
    """Generate natural language reasoning and explanations for financial decisions."""

    def __init__(self):
        self.use_openai = bool(settings.OPENAI_API_KEY)
        if self.use_openai:
            logger.info("OpenAI API key found, using LLM-powered responses")
        else:
            logger.info("No OpenAI key, using rule-based response generation")

    def generate_reasoning(
        self,
        parsed_query: Dict,
        emi_details: Dict,
        affordability: Optional[Dict],
        rag_context: str,
        relevant_rules: List[str],
        decision: str,
    ) -> Dict[str, str]:
        """
        Generate reasoning text and explanation for the financial decision.
        Returns dict with 'reasoning' and 'explanation' keys.
        """
        if self.use_openai:
            return self._generate_with_openai(
                parsed_query, emi_details, affordability, rag_context, relevant_rules, decision
            )
        else:
            return self._generate_rule_based(
                parsed_query, emi_details, affordability, relevant_rules, decision
            )

    def _generate_with_openai(
        self,
        parsed_query: Dict,
        emi_details: Dict,
        affordability: Optional[Dict],
        rag_context: str,
        relevant_rules: List[str],
        decision: str,
    ) -> Dict[str, str]:
        """Use OpenAI to generate a natural language response."""
        try:
            from openai import OpenAI

            client = OpenAI(api_key=settings.OPENAI_API_KEY)

            prompt = self._build_prompt(
                parsed_query, emi_details, affordability, rag_context, relevant_rules, decision
            )

            response = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a knowledgeable financial advisor. Speak plainly and warmly, "
                            "like a trusted friend who happens to understand money really well. "
                            "Avoid jargon unless you explain it. Never use em dashes. "
                            "Give concrete, actionable advice based on the data provided."
                        )
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.4,
                max_tokens=600,
            )

            full_text = response.choices[0].message.content.strip()

            # Split into reasoning (first paragraph) and explanation (rest)
            paragraphs = [p.strip() for p in full_text.split("\n\n") if p.strip()]
            reasoning = paragraphs[0] if paragraphs else full_text
            explanation = "\n\n".join(paragraphs[1:]) if len(paragraphs) > 1 else ""

            return {
                "reasoning": reasoning,
                "explanation": explanation or self._build_explanation(
                    emi_details, affordability, decision
                ),
            }

        except Exception as e:
            logger.error(f"OpenAI call failed, falling back to rule-based: {e}")
            return self._generate_rule_based(
                parsed_query, emi_details, affordability, relevant_rules, decision
            )

    def _build_prompt(
        self,
        parsed_query: Dict,
        emi_details: Dict,
        affordability: Optional[Dict],
        rag_context: str,
        relevant_rules: List[str],
        decision: str,
    ) -> str:
        """Construct the augmented prompt with RAG context."""
        sections = []

        sections.append(f"User question: {parsed_query.get('raw_query', 'N/A')}")
        sections.append(f"\nOur analysis says: {decision}")

        sections.append(f"\nLoan details:")
        sections.append(f"  Amount: Rs.{emi_details.get('principal', 0):,.0f}")
        sections.append(f"  Rate: {emi_details.get('interest_rate', 0)}% per year")
        sections.append(f"  Tenure: {emi_details.get('tenure_years', 0)} years")
        sections.append(f"  Monthly EMI: Rs.{emi_details.get('monthly_emi', 0):,.0f}")
        sections.append(f"  Total interest: Rs.{emi_details.get('total_interest', 0):,.0f}")

        if affordability:
            sections.append(f"\nAffordability:")
            sections.append(f"  EMI/Income ratio: {affordability.get('emi_to_income_percent', 'N/A')}%")
            sections.append(f"  Remaining income after EMI: Rs.{affordability.get('remaining_income', 0):,.0f}")

        if relevant_rules:
            sections.append(f"\nRelevant financial rules from our knowledge base:")
            for i, rule in enumerate(relevant_rules[:5], 1):
                sections.append(f"  {i}. {rule}")

        if rag_context:
            sections.append(f"\nAdditional context from financial knowledge base:")
            sections.append(rag_context[:1500])

        sections.append(
            "\nBased on all this, provide a clear, warm explanation of why this decision "
            "was reached. Include practical suggestions. Keep it under 200 words. "
            "Do not use em dashes. Write like you're talking to a friend."
        )

        return "\n".join(sections)

    def _generate_rule_based(
        self,
        parsed_query: Dict,
        emi_details: Dict,
        affordability: Optional[Dict],
        relevant_rules: List[str],
        decision: str,
    ) -> Dict[str, str]:
        """Generate structured response without an LLM, using templates and rules."""
        reasoning = self._build_reasoning(parsed_query, emi_details, affordability, decision)
        explanation = self._build_explanation(emi_details, affordability, decision)

        return {
            "reasoning": reasoning,
            "explanation": explanation,
        }

    def _build_reasoning(
        self,
        parsed_query: Dict,
        emi_details: Dict,
        affordability: Optional[Dict],
        decision: str,
    ) -> str:
        """Build specific, data-driven reasoning text. No generic filler."""
        amount = emi_details.get("principal", 0)
        rate = emi_details.get("interest_rate", 0)
        tenure = emi_details.get("tenure_years", 0)
        emi = emi_details.get("monthly_emi", 0)
        total_interest = emi_details.get("total_interest", 0)

        amount_lakhs = amount / 100_000
        interest_lakhs = total_interest / 100_000
        interest_pct = (total_interest / amount * 100) if amount > 0 else 0

        parts = []

        # Opening: always state the hard numbers first
        parts.append(
            f"For a {amount_lakhs:.1f} lakh loan at {rate}% over {tenure} years, "
            f"your EMI would be Rs.{emi:,.0f}/month. "
            f"Total interest: Rs.{interest_lakhs:.1f} lakhs ({interest_pct:.0f}% of the borrowed amount). "
            f"Total repayment: Rs.{(amount + total_interest)/100_000:.1f} lakhs."
        )

        # Affordability analysis with specific thresholds
        if affordability:
            ratio_pct = affordability.get("emi_to_income_percent", 0)
            remaining = affordability.get("remaining_income", 0)

            if ratio_pct > 0:
                if ratio_pct <= 25:
                    parts.append(
                        f"EMI consumes {ratio_pct:.0f}% of your income, well below the recommended 30% limit. "
                        f"Rs.{remaining:,.0f} remains for expenses, savings, and emergencies."
                    )
                elif ratio_pct <= 30:
                    parts.append(
                        f"EMI is {ratio_pct:.0f}% of income, right at the recommended 30% threshold. "
                        f"Rs.{remaining:,.0f} left after EMI provides a reasonable buffer."
                    )
                elif ratio_pct <= 40:
                    parts.append(
                        f"EMI consumes {ratio_pct:.0f}% of income, exceeding the recommended 30% threshold. "
                        f"Only Rs.{remaining:,.0f} remains. Financial advisors flag this as stretched."
                    )
                elif ratio_pct <= 50:
                    parts.append(
                        f"EMI takes {ratio_pct:.0f}% of income. This exceeds safe limits significantly. "
                        f"Rs.{remaining:,.0f} remaining is inadequate for most households. "
                        f"Any unexpected expense could cause default."
                    )
                else:
                    parts.append(
                        f"EMI consumes {ratio_pct:.0f}% of income, which is financially unsustainable. "
                        f"Only Rs.{remaining:,.0f} left. This level of debt burden almost always leads to stress."
                    )

        # Interest burden commentary
        if interest_pct > 100:
            parts.append(
                f"Total interest exceeds the loan principal. You end up paying more than double."
            )
        elif interest_pct > 75:
            parts.append(
                f"Total interest at {interest_pct:.0f}% of principal is very heavy. "
                f"A shorter tenure or lower rate would substantially reduce this."
            )
        elif interest_pct > 50:
            parts.append(
                f"Interest cost is {interest_pct:.0f}% of the loan amount, which is moderate to high. "
                f"Consider prepaying 1-2 EMIs per year to cut this down."
            )

        return " ".join(parts)

    def _build_explanation(
        self,
        emi_details: Dict,
        affordability: Optional[Dict],
        decision: str,
    ) -> str:
        """Build the 'Why this recommendation?' explanation."""
        factors = []

        total_interest = emi_details.get("total_interest", 0)
        principal = emi_details.get("principal", 0)
        rate = emi_details.get("interest_rate", 0)
        tenure = emi_details.get("tenure_years", 0)

        # Interest burden assessment
        if principal > 0:
            interest_ratio = total_interest / principal
            if interest_ratio > 0.8:
                factors.append(
                    f"The total interest ({total_interest/100_000:.1f}L) is very high relative to "
                    f"the loan amount. You are paying significantly more than what you borrowed."
                )
            elif interest_ratio > 0.5:
                factors.append(
                    f"You would pay about {interest_ratio*100:.0f}% of the loan amount as interest, "
                    f"which adds up to {total_interest/100_000:.1f} lakhs over the full tenure."
                )
            else:
                factors.append(
                    f"The interest cost is reasonable at {total_interest/100_000:.1f} lakhs, "
                    f"about {interest_ratio*100:.0f}% of the loan amount."
                )

        # Rate assessment
        if rate > 12:
            factors.append(
                f"The interest rate of {rate}% is on the higher end. "
                f"Depending on your credit score, you might negotiate a better rate."
            )
        elif rate > 9:
            factors.append(
                f"The rate of {rate}% is moderate. Shopping around with different banks "
                f"could potentially save you 0.5 to 1% on the rate."
            )
        elif rate > 0:
            factors.append(
                f"At {rate}%, the interest rate is competitive. This is a reasonable rate "
                f"for the current market."
            )

        # Tenure assessment
        if tenure > 15:
            factors.append(
                f"A {tenure}-year tenure means lower EMIs but significantly more interest paid overall. "
                f"Consider if you could manage a shorter tenure to save on interest."
            )
        elif tenure > 7:
            factors.append(
                f"The {tenure}-year tenure strikes a reasonable balance between "
                f"monthly affordability and total cost."
            )
        elif tenure >= 1:
            factors.append(
                f"A {tenure}-year tenure keeps the total interest low, "
                f"though the monthly EMIs will be higher."
            )

        # Affordability context
        if affordability:
            ratio = affordability.get("affordability_ratio", 0)
            existing = affordability.get("existing_emi_burden", 0)

            if existing > 0:
                factors.append(
                    f"You already have Rs.{existing:,.0f} in monthly EMI obligations. "
                    f"This new loan would bring your total to Rs.{affordability.get('total_emi_burden', 0):,.0f}."
                )

            if ratio < 0.3:
                factors.append(
                    "Your income comfortably supports this EMI, with plenty of room "
                    "for savings and unexpected expenses."
                )
            elif ratio < 0.5:
                factors.append(
                    "While technically affordable, this EMI level leaves limited room "
                    "for savings. Building an emergency fund before taking this loan would be wise."
                )

        return "\n\n".join(factors)
