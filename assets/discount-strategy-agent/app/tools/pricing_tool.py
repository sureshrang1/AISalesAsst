"""Tool: get_pricing_conditions — reads pricing condition records via MCP."""
import logging
from typing import Any

from langchain_core.tools import tool

logger = logging.getLogger(__name__)


def make_get_pricing_conditions_tool(mcp_tools: list):
    """Factory that returns a LangChain tool bound to the provided MCP tools."""

    def _find(name: str):
        for t in mcp_tools:
            if name in t.name:
                return t
        return None

    @tool
    async def get_pricing_conditions(
        sales_order_id: str,
        sales_order_item: str = "",
    ) -> list[dict[str, Any]]:
        """Retrieve pricing condition records for a sales order or a specific item.

        Args:
            sales_order_id: The 10-character SAP sales order number.
            sales_order_item: Optional 6-character item number (e.g. '000010').
                              If empty, returns header-level pricing conditions.

        Returns:
            A list of condition records with condition_type, description,
            rate_amount, rate_ratio, condition_amount, condition_class, currency.
        """
        if sales_order_item:
            tool_fn = _find("list_salesorderitempricingelement_for_sap_self")
            if not tool_fn:
                raise ValueError("Item pricing element MCP tool not available.")
            result = await tool_fn.ainvoke({
                "filter": f"SalesOrder eq '{sales_order_id}' and SalesOrderItem eq '{sales_order_item}'",
                "select": (
                    "SalesOrder,SalesOrderItem,ConditionType,PriceElementDescription,"
                    "ConditionRateAmount,ConditionRateRatio,ConditionAmount,ConditionBaseAmount,"
                    "TransactionCurrency,ConditionClass,ConditionIsManuallyChanged,ConditionInactiveReason"
                ),
                "top": 100,
            })
        else:
            tool_fn = _find("list_salesorderpricingelement_for_sap_self")
            if not tool_fn:
                raise ValueError("Header pricing element MCP tool not available.")
            result = await tool_fn.ainvoke({
                "filter": f"SalesOrder eq '{sales_order_id}'",
                "select": (
                    "SalesOrder,ConditionType,PriceElementDescription,"
                    "ConditionRateAmount,ConditionRateRatio,ConditionAmount,ConditionBaseAmount,"
                    "TransactionCurrency,ConditionClass,ConditionInactiveReason"
                ),
                "top": 100,
            })

        records = result.get("value", []) if isinstance(result, dict) else []
        conditions = [
            {
                "condition_type": rec.get("ConditionType", ""),
                "description": rec.get("PriceElementDescription", ""),
                "rate_amount": float(rec.get("ConditionRateAmount") or 0),
                "rate_ratio": float(rec.get("ConditionRateRatio") or 0),
                "condition_amount": float(rec.get("ConditionAmount") or 0),
                "condition_base_amount": float(rec.get("ConditionBaseAmount") or 0),
                "condition_class": rec.get("ConditionClass", ""),
                "currency": rec.get("TransactionCurrency", ""),
                "inactive_reason": rec.get("ConditionInactiveReason", ""),
            }
            for rec in records
            if not rec.get("ConditionInactiveReason")  # skip inactive conditions
        ]
        logger.info(
            "M2.achieved: pricing conditions retrieved, %d records found for order %s",
            len(conditions),
            sales_order_id,
        )
        return conditions

    return get_pricing_conditions
