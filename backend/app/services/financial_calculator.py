"""
Financial calculation engine.
Handles EMI, interest, affordability, and amortization computations.
All formulas use standard financial math.
"""

import math
from typing import List, Dict, Optional


class FinancialCalculator:
    """Pure calculation functions for loan and EMI analysis."""

    @staticmethod
    def calculate_emi(principal: float, annual_rate: float, tenure_years: int) -> float:
        """
        Calculate monthly EMI using the standard reducing balance formula.
        EMI = P * r * (1+r)^n / ((1+r)^n - 1)
        where P = principal, r = monthly rate, n = total months
        """
        if principal <= 0 or tenure_years <= 0:
            return 0.0

        if annual_rate <= 0:
            return round(principal / (tenure_years * 12), 2)

        monthly_rate = annual_rate / (12 * 100)
        months = tenure_years * 12
        numerator = principal * monthly_rate * math.pow(1 + monthly_rate, months)
        denominator = math.pow(1 + monthly_rate, months) - 1
        emi = numerator / denominator
        return round(emi, 2)

    @staticmethod
    def calculate_total_interest(principal: float, emi: float, tenure_years: int) -> float:
        """Total interest paid over the loan lifetime."""
        total_paid = emi * tenure_years * 12
        return round(total_paid - principal, 2)

    @staticmethod
    def calculate_total_payment(emi: float, tenure_years: int) -> float:
        """Total amount paid (principal + interest)."""
        return round(emi * tenure_years * 12, 2)

    @staticmethod
    def calculate_affordability_ratio(emi: float, monthly_income: float) -> float:
        """
        What fraction of monthly income goes toward this EMI.
        Lower is better. Above 0.4 is generally risky.
        """
        if monthly_income <= 0:
            return 999.0  # Effectively infinite
        return round(emi / monthly_income, 4)

    @staticmethod
    def get_amortization_schedule(
        principal: float, annual_rate: float, tenure_years: int
    ) -> List[Dict]:
        """
        Month-by-month amortization table showing how payments
        split between principal and interest over time.
        """
        monthly_rate = annual_rate / (12 * 100)
        months = tenure_years * 12
        emi = FinancialCalculator.calculate_emi(principal, annual_rate, tenure_years)

        schedule = []
        balance = principal

        for month in range(1, months + 1):
            interest_part = balance * monthly_rate if monthly_rate > 0 else 0
            principal_part = emi - interest_part
            balance -= principal_part

            schedule.append({
                "month": month,
                "emi": round(emi, 2),
                "principal": round(principal_part, 2),
                "interest": round(interest_part, 2),
                "balance": round(max(balance, 0), 2),
            })

        return schedule

    @staticmethod
    def yearly_breakdown(
        principal: float, annual_rate: float, tenure_years: int
    ) -> List[Dict]:
        """Aggregate amortization data by year for chart display."""
        schedule = FinancialCalculator.get_amortization_schedule(
            principal, annual_rate, tenure_years
        )
        yearly = []

        for year in range(1, tenure_years + 1):
            start_idx = (year - 1) * 12
            end_idx = year * 12
            year_months = schedule[start_idx:end_idx]

            if not year_months:
                continue

            yearly.append({
                "year": year,
                "total_emi": round(sum(m["emi"] for m in year_months), 2),
                "principal_paid": round(sum(m["principal"] for m in year_months), 2),
                "interest_paid": round(sum(m["interest"] for m in year_months), 2),
                "remaining_balance": year_months[-1]["balance"],
            })

        return yearly

    @staticmethod
    def assess_affordability(
        emi: float,
        monthly_income: float,
        existing_emis: float = 0,
    ) -> Dict:
        """
        Full affordability assessment considering existing obligations.
        Returns a breakdown with clear thresholds.
        """
        if monthly_income <= 0:
            return {
                "affordability_ratio": 999.0,
                "emi_to_income_percent": 999.0,
                "remaining_income": 0,
                "is_affordable": False,
                "existing_emi_burden": existing_emis,
                "total_emi_burden": emi + existing_emis,
            }

        total_emi = emi + existing_emis
        ratio = total_emi / monthly_income
        remaining = monthly_income - total_emi

        return {
            "affordability_ratio": round(ratio, 4),
            "emi_to_income_percent": round(ratio * 100, 2),
            "remaining_income": round(remaining, 2),
            "is_affordable": ratio < 0.5 and remaining > 10000,
            "existing_emi_burden": existing_emis,
            "total_emi_burden": round(total_emi, 2),
        }

    @staticmethod
    def interest_burden_ratio(total_interest: float, principal: float) -> float:
        """How much extra you pay in interest relative to the loan amount."""
        if principal <= 0:
            return 0.0
        return round(total_interest / principal, 4)

    @staticmethod
    def generate_alternatives(
        principal: float,
        annual_rate: float,
        tenure_years: int,
    ) -> List[Dict]:
        """
        Generate a few alternative loan configurations the user might consider.
        Includes shorter tenure, lower rate, and partial prepayment scenarios.
        """
        original_emi = FinancialCalculator.calculate_emi(principal, annual_rate, tenure_years)
        original_total = FinancialCalculator.calculate_total_payment(original_emi, tenure_years)
        alternatives = []

        # Shorter tenure options
        for shorter in [tenure_years - 2, tenure_years - 3]:
            if shorter >= 1:
                alt_emi = FinancialCalculator.calculate_emi(principal, annual_rate, shorter)
                alt_total = FinancialCalculator.calculate_total_payment(alt_emi, shorter)
                alt_interest = FinancialCalculator.calculate_total_interest(principal, alt_emi, shorter)
                savings = original_total - alt_total

                alternatives.append({
                    "description": f"Reduce tenure to {shorter} years",
                    "emi": alt_emi,
                    "total_interest": alt_interest,
                    "total_payment": alt_total,
                    "savings_vs_original": round(savings, 2),
                    "tenure_years": shorter,
                    "interest_rate": annual_rate,
                })

        # Lower interest rate scenarios
        for rate_cut in [0.5, 1.0]:
            lower_rate = annual_rate - rate_cut
            if lower_rate > 0:
                alt_emi = FinancialCalculator.calculate_emi(principal, lower_rate, tenure_years)
                alt_total = FinancialCalculator.calculate_total_payment(alt_emi, tenure_years)
                alt_interest = FinancialCalculator.calculate_total_interest(principal, alt_emi, tenure_years)
                savings = original_total - alt_total

                alternatives.append({
                    "description": f"Negotiate rate down to {lower_rate:.2f}%",
                    "emi": alt_emi,
                    "total_interest": alt_interest,
                    "total_payment": alt_total,
                    "savings_vs_original": round(savings, 2),
                    "tenure_years": tenure_years,
                    "interest_rate": lower_rate,
                })

        # Larger down payment (reduce principal by 10-20%)
        for pct in [10, 20]:
            reduced = principal * (1 - pct / 100)
            alt_emi = FinancialCalculator.calculate_emi(reduced, annual_rate, tenure_years)
            alt_total = FinancialCalculator.calculate_total_payment(alt_emi, tenure_years)
            alt_interest = FinancialCalculator.calculate_total_interest(reduced, alt_emi, tenure_years)
            savings = original_total - alt_total

            alternatives.append({
                "description": f"Increase down payment by {pct}% (borrow {reduced/100000:.1f}L instead)",
                "emi": alt_emi,
                "total_interest": alt_interest,
                "total_payment": alt_total,
                "savings_vs_original": round(savings, 2),
                "tenure_years": tenure_years,
                "interest_rate": annual_rate,
            })

        return alternatives

    @staticmethod
    def what_if_analysis(
        principal: float,
        base_rate: float,
        base_tenure: int,
        alternate_rates: Optional[List[float]] = None,
        alternate_tenures: Optional[List[int]] = None,
    ) -> List[Dict]:
        """
        Compare the base scenario against various rate/tenure combinations
        so the user can see how changes affect their payments.
        """
        scenarios = []

        # Base scenario
        base_emi = FinancialCalculator.calculate_emi(principal, base_rate, base_tenure)
        base_interest = FinancialCalculator.calculate_total_interest(principal, base_emi, base_tenure)
        base_total = FinancialCalculator.calculate_total_payment(base_emi, base_tenure)

        scenarios.append({
            "label": f"Current: {base_rate}% for {base_tenure} yrs",
            "emi": base_emi,
            "total_interest": base_interest,
            "total_payment": base_total,
            "interest_rate": base_rate,
            "tenure_years": base_tenure,
        })

        # Rate variations
        rates = alternate_rates or [base_rate - 1, base_rate - 0.5, base_rate + 0.5, base_rate + 1]
        for rate in rates:
            if rate <= 0 or rate == base_rate:
                continue
            emi = FinancialCalculator.calculate_emi(principal, rate, base_tenure)
            interest = FinancialCalculator.calculate_total_interest(principal, emi, base_tenure)
            total = FinancialCalculator.calculate_total_payment(emi, base_tenure)
            scenarios.append({
                "label": f"{rate}% for {base_tenure} yrs",
                "emi": emi,
                "total_interest": interest,
                "total_payment": total,
                "interest_rate": rate,
                "tenure_years": base_tenure,
            })

        # Tenure variations
        tenures = alternate_tenures or [t for t in [3, 5, 10, 15, 20] if t != base_tenure and t >= 1]
        for tenure in tenures:
            emi = FinancialCalculator.calculate_emi(principal, base_rate, tenure)
            interest = FinancialCalculator.calculate_total_interest(principal, emi, tenure)
            total = FinancialCalculator.calculate_total_payment(emi, tenure)
            scenarios.append({
                "label": f"{base_rate}% for {tenure} yrs",
                "emi": emi,
                "total_interest": interest,
                "total_payment": total,
                "interest_rate": base_rate,
                "tenure_years": tenure,
            })

        return scenarios
