"""Tool: calculate_margin_and_headroom — pure Python margin calculation."""
import logging
from typing import Any

from langchain_core.tools import tool

logger = logging.getLogger(__name__)


@tool
def calculate_margin_and_headroom(
    net_amount: float,
    cost_amount: float,
    target_margin_pct: float,
) -> dict[str, Any]:
    """Calculate the current margin and maximum allowable discount headroom.

    Args:
        net_amount: Current net selling amount (revenue) in transaction currency.
        cost_amount: Total cost of goods / services for this order.
        target_margin_pct: Minimum acceptable gross margin as a percentage (e.g. 25.0 for 25%).

    Returns:
        A dict with current_margin_pct, headroom_pct, max_discount_pct,
        and margin_status ('above_target', 'at_target', 'below_target').
    """
    if net_amount <= 0:
        raise ValueError("net_amount must be greater than zero.")
    if cost_amount < 0:
        raise ValueError("cost_amount cannot be negative.")

    gross_profit = net_amount - cost_amount
    current_margin_pct = (gross_profit / net_amount) * 100.0

    # Minimum net amount that keeps margin >= target
    min_net_amount = cost_amount / (1 - target_margin_pct / 100) if target_margin_pct < 100 else cost_amount
    max_discount_amount = max(0.0, net_amount - min_net_amount)
    max_discount_pct = (max_discount_amount / net_amount) * 100.0
    headroom_pct = max(0.0, current_margin_pct - target_margin_pct)

    if current_margin_pct > target_margin_pct:
        margin_status = "above_target"
    elif abs(current_margin_pct - target_margin_pct) < 0.01:
        margin_status = "at_target"
    else:
        margin_status = "below_target"

    result = {
        "current_margin_pct": round(current_margin_pct, 2),
        "headroom_pct": round(headroom_pct, 2),
        "max_discount_pct": round(max_discount_pct, 2),
        "max_discount_amount": round(max_discount_amount, 2),
        "min_net_amount": round(min_net_amount, 2),
        "margin_status": margin_status,
    }
    logger.info(
        "M3.achieved: margin evaluated at %.1f%%, headroom is %.1f%%",
        result["current_margin_pct"],
        result["headroom_pct"],
    )
    return result
