"""
Natural language query parser.
Extracts structured financial data (amounts, rates, tenure, income)
from free-text user queries using regex patterns.
"""

import re
from typing import Dict, Optional, Any
from app.utils.logger import get_logger

logger = get_logger("query_parser")


class QueryParser:
    """Extract structured loan parameters from natural language queries."""

    # Loan type keywords
    LOAN_TYPE_KEYWORDS = {
        "home": ["home", "house", "flat", "apartment", "property", "housing", "mortgage", "plot"],
        "personal": ["personal", "consumer"],
        "car": ["car", "vehicle", "auto", "bike", "two-wheeler", "automobile"],
        "education": ["education", "study", "college", "university", "tuition", "course", "mba", "abroad"],
        "business": ["business", "startup", "commercial", "enterprise"],
    }

    def parse(self, query: str) -> Dict[str, Any]:
        """
        Parse a free-text financial query into structured components.
        Returns a dictionary with extracted values (or None where not found).
        """
        clean_query = query.strip()

        result = {
            "loan_amount": self._extract_amount(clean_query),
            "interest_rate": self._extract_rate(clean_query),
            "tenure_years": self._extract_tenure(clean_query),
            "monthly_income": self._extract_income(clean_query),
            "loan_type": self._extract_loan_type(clean_query),
            "raw_query": clean_query,
        }

        logger.info(f"Parsed query: amount={result['loan_amount']}, "
                     f"rate={result['interest_rate']}, tenure={result['tenure_years']}, "
                     f"type={result['loan_type']}")

        return result

    def _extract_amount(self, text: str) -> Optional[float]:
        """
        Extract monetary amount from text.
        Handles formats like: 15L, 15 lakhs, Rs 15,00,000, 1.5 crore, etc.
        """
        text_lower = text.lower()

        # Pattern: number followed by crore/cr
        match = re.search(
            r'(?:₹|rs\.?|inr\.?)\s*(\d+(?:\.\d+)?)\s*(?:cr|crore)s?',
            text_lower
        )
        if match:
            return float(match.group(1)) * 10_000_000

        match = re.search(r'(\d+(?:\.\d+)?)\s*(?:cr|crore)s?', text_lower)
        if match:
            return float(match.group(1)) * 10_000_000

        # Pattern: number followed by lakh/lac/L
        match = re.search(
            r'(?:₹|rs\.?|inr\.?)\s*(\d+(?:\.\d+)?)\s*(?:l(?:akh|ac)?s?)\b',
            text_lower
        )
        if match:
            return float(match.group(1)) * 100_000

        match = re.search(r'(\d+(?:\.\d+)?)\s*(?:l(?:akh|ac)?s?)\b', text_lower)
        if match:
            return float(match.group(1)) * 100_000

        # Pattern: currency symbol followed by a large number (Indian format: 15,00,000)
        match = re.search(r'(?:₹|rs\.?|inr\.?)\s*([\d,]+(?:\.\d+)?)', text_lower)
        if match:
            num_str = match.group(1).replace(',', '')
            value = float(num_str)
            if value >= 10_000:
                return value

        # Bare large number (at least 5 digits, likely a loan amount)
        match = re.search(r'\b(\d{5,}(?:\.\d+)?)\b', text_lower)
        if match:
            return float(match.group(1))

        return None

    def _extract_rate(self, text: str) -> Optional[float]:
        """Extract interest rate percentage from text."""
        text_lower = text.lower()

        # "at 7.75%" or "7.75 percent" or "@ 8.5%"
        patterns = [
            r'(?:at|@)\s*(\d+(?:\.\d+)?)\s*(?:%|percent)',
            r'(\d+(?:\.\d+)?)\s*(?:%|percent)\s*(?:interest|rate|p\.?a\.?|per\s*annum)?',
            r'(?:interest|rate)\s*(?:of|is|:)?\s*(\d+(?:\.\d+)?)',
            r'(\d+(?:\.\d+)?)\s*(?:p\.?a\.?|per\s*annum)',
        ]

        for pattern in patterns:
            match = re.search(pattern, text_lower)
            if match:
                rate = float(match.group(1))
                # Sanity check: interest rates are typically between 1 and 40
                if 1 <= rate <= 40:
                    return rate

        return None

    def _extract_tenure(self, text: str) -> Optional[int]:
        """Extract loan tenure (in years) from text."""
        text_lower = text.lower()

        # "for 7 years" or "7 year tenure" or "tenure of 7 years"
        patterns = [
            r'(?:for|of|tenure|period)\s*(?:of\s*)?(\d+)\s*(?:year|yr)s?',
            r'(\d+)\s*(?:year|yr)s?\s*(?:tenure|term|period|loan)',
            r'(\d+)\s*(?:year|yr)s?',
        ]

        for pattern in patterns:
            match = re.search(pattern, text_lower)
            if match:
                years = int(match.group(1))
                # Sanity: loan tenures are 1-30 years
                if 1 <= years <= 30:
                    return years

        # Check for months
        match = re.search(r'(\d+)\s*month', text_lower)
        if match:
            months = int(match.group(1))
            if 6 <= months <= 360:
                return max(1, months // 12)

        return None

    def _extract_income(self, text: str) -> Optional[float]:
        """Extract monthly income from text."""
        text_lower = text.lower()

        # "income of 80000" or "salary is 1.2 lakh" or "earning 75k"
        income_patterns = [
            r'(?:income|salary|earn(?:ing)?|take\s*home|ctc)\s*(?:is|of|:)?\s*(?:₹|rs\.?|inr\.?)?\s*(\d+(?:\.\d+)?)\s*(?:l(?:akh|ac)?s?|k)',
            r'(?:income|salary|earn(?:ing)?|take\s*home)\s*(?:is|of|:)?\s*(?:₹|rs\.?|inr\.?)?\s*([\d,]+(?:\.\d+)?)',
        ]

        for pattern in income_patterns:
            match = re.search(pattern, text_lower)
            if match:
                amount_str = match.group(1).replace(',', '')
                amount = float(amount_str)

                # Detect multiplier
                context = text_lower[match.start():match.end() + 10]
                if 'l' in context.split()[-1] or 'lac' in context or 'lakh' in context:
                    return amount * 100_000
                elif 'k' in context.split()[-1]:
                    return amount * 1_000
                elif amount < 500:
                    # Probably in lakhs (like "income 1.2")
                    return amount * 100_000
                else:
                    return amount

        return None

    def _extract_loan_type(self, text: str) -> Optional[str]:
        """Identify the type of loan from contextual keywords."""
        text_lower = text.lower()

        for loan_type, keywords in self.LOAN_TYPE_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return loan_type

        # Default guess based on amount ranges
        amount = self._extract_amount(text)
        if amount:
            if amount >= 2_000_000:
                return "home"
            elif amount >= 500_000:
                return "personal"
            elif amount >= 200_000:
                return "car"

        return "other"

    def build_query_summary(self, parsed: Dict) -> str:
        """Create a readable summary of what was understood from the query."""
        parts = []

        if parsed.get("loan_type") and parsed["loan_type"] != "other":
            parts.append(f"{parsed['loan_type'].title()} loan")
        else:
            parts.append("Loan")

        if parsed.get("loan_amount"):
            amount = parsed["loan_amount"]
            if amount >= 10_000_000:
                parts.append(f"of {amount/10_000_000:.2f} Cr")
            elif amount >= 100_000:
                parts.append(f"of {amount/100_000:.1f} Lakhs")
            else:
                parts.append(f"of Rs.{amount:,.0f}")

        if parsed.get("interest_rate"):
            parts.append(f"at {parsed['interest_rate']}% p.a.")

        if parsed.get("tenure_years"):
            parts.append(f"for {parsed['tenure_years']} years")

        if parsed.get("monthly_income"):
            income = parsed["monthly_income"]
            if income >= 100_000:
                parts.append(f"(income: {income/100_000:.1f}L/month)")
            else:
                parts.append(f"(income: Rs.{income:,.0f}/month)")

        return " ".join(parts)
