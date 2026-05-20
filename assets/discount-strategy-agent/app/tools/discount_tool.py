"""Tool: generate_discount_scenarios — pure Python scenario generator."""
import logging
from typing import Any

from langchain_core.tools import tool

logger = logging.getLogger(__name__)


@tool
def generate_discount_scenarios(
    net_amount: float,
    max_discount_pct: float,
    currency: str,
    cost_amount: float,
    condition_types: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Generate three discount scenarios (conservative, moderate, aggressive).

    Args:
        net_amount: Current net selling amount in transaction currency.
        max_discount_pct: Maximum allowable discount percentage that keeps margin above target.
        currency: ISO currency code (e.g. 'EUR', 'USD').
        cost_amount: Total cost to calculate resulting margin for each scenario.
        condition_types: Optional list of existing discount condition types on the order.

    Returns:
        A list of three scenario dicts, each with scenario name, discount_pct,
        discount_amount, resulting_net, and resulting_margin_pct.
    """
    if net_amount <= 0:
        raise ValueError("net_amount must be greater than zero.")
    if max_discount_pct < 0:
        raise ValueError("max_discount_pct cannot be negative.")

    # Three tiers: 25%, 50%, 100% of available headroom
    tiers = [
        ("conservative", 0.25),
        ("moderate", 0.50),
        ("aggressive", 1.00),
    ]

    scenarios = []
    for name, fraction in tiers:
        discount_pct = round(max_discount_pct * fraction, 2)
        discount_amount = round(net_amount * discount_pct / 100, 2)
        resulting_net = round(net_amount - discount_amount, 2)
        resulting_margin_pct = (
            round(((resulting_net - cost_amount) / resulting_net) * 100, 2)
            if resulting_net > 0
            else 0.0
        )
        scenarios.append({
            "scenario": name,
            "discount_pct": discount_pct,
            "discount_amount": discount_amount,
            "discount_amount_currency": currency,
            "resulting_net": resulting_net,
            "resulting_net_currency": currency,
            "resulting_margin_pct": resulting_margin_pct,
            "existing_condition_types": condition_types or [],
        })

    logger.info("M4.achieved: %d discount recommendations generated", len(scenarios))
    return scenarios
