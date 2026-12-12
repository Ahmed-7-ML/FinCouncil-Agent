"""
! The Deterministic Tools to help agents
! Keeping Business rules and thresholds in pure python, 
! therefore they cannot be hallucinated and can be tested in milliseconds
"""

DOA_CONTROLLER_THRESHOLD = 25_000.0
DOA_CFO_THRESHOLD = 100_000.0
DEFAULT_DISCOUNT_RATE = 0.10
MAX_PAYBACK_MONTHS = 24.0
MIN_ROI_PERCENT = 20.0

def get_doa_tier(amount: float) -> str:
    """
    Returns the corporate delegation of authority approval tier
    """
    if amount <= DOA_CONTROLLER_THRESHOLD:
        return "tier 1 - department manager"
    elif amount <= DOA_CFO_THRESHOLD:
        return "tier 2 - financial officier"
    return "tier 3 - chief executive officier, investment committe"

def compute_financial_metrics(
    amount: float,
    expected_annual_benefit: float,
    project_years: int,
    discount_rate: float = DEFAULT_DISCOUNT_RATE
) -> dict[str, float | bool | None]:
    """
    Calculate total benefit, net benefit, roi, payback month and npv for a proposal
    """
    total_benefit = expected_annual_benefit * project_years
    net_benefit = total_benefit - amount
    roi = (net_benefit / amount) * 100

    payback_months = (amount / expected_annual_benefit) * 12 if expected_annual_benefit > 0 else None

    npv = -amount + sum(
        expected_annual_benefit / ((1 + discount_rate) ** year)
        for year in range(1, project_years + 1)
    )

    return {
        'total_cost': amount,
        'total_benefit': total_benefit,
        'net_benefit': net_benefit,
        'roi': roi,
        'payback_months': payback_months,
        'npv': npv
    }

def evaluate_signoff_requirement(
    amount: float,
    decision: str,
    risk_level: str,
) -> tuple[str, bool]:
    """
    Determine deterministic signoff requirement based on amount, decision and risk level
    """
    reasons: list[str] = []
    if amount > DOA_CFO_THRESHOLD:
        reasons.append("Amount exceeds CFO approval threshold.")

    if risk_level == "HIGH":
        reasons.append("Risk level is HIGH.")

    if decision.upper() in {"REJECT", "ESCALATE"}:
        reasons.append(f"Decision is {decision.upper()}.")

    if not reasons:
        return (
            "Within policy bounds; standard manager approval applies.",
            False,
        )

    return "; ".join(reasons), True
