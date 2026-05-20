"""Tool: get_sales_order_context — fetches sales order header and items via MCP."""
import logging
from typing import Any

from langchain_core.tools import tool

logger = logging.getLogger(__name__)


def make_get_sales_order_context_tool(mcp_tools: list):
    """Factory that returns a LangChain tool bound to the provided MCP tools."""

    def _find(name: str):
        for t in mcp_tools:
            if name in t.name:
                return t
        return None

    @tool
    async def get_sales_order_context(sales_order_id: str) -> dict[str, Any]:
        """Retrieve the header and line items for a sales order from SAP S/4HANA.

        Args:
            sales_order_id: The 10-character SAP sales order number (e.g. '0000001234').

        Returns:
            A dict containing order_id, sold_to_party, total_net_amount, currency,
            pricing_date, and a list of items.
        """
        header_tool = _find("get_salesorder_for_sap_self")
        items_tool = _find("list_salesorderitem_for_sap_self")

        if not header_tool or not items_tool:
            raise ValueError("Required Sales Order MCP tools not available.")

        header = await header_tool.ainvoke({
            "salesorder": sales_order_id,
            "select": "SalesOrder,SoldToParty,TotalNetAmount,TransactionCurrency,PricingDate,SDPricingProcedure,SalesOrganization",
        })

        items_result = await items_tool.ainvoke({
            "filter": f"SalesOrder eq '{sales_order_id}'",
            "select": "SalesOrder,SalesOrderItem,Product,RequestedQuantity,NetAmount,TransactionCurrency,ProfitCenter,Plant",
            "top": 100,
        })

        items = items_result.get("value", []) if isinstance(items_result, dict) else []

        order_data = {
            "order_id": header.get("SalesOrder", sales_order_id),
            "sold_to_party": header.get("SoldToParty", ""),
            "total_net_amount": float(header.get("TotalNetAmount", 0)),
            "currency": header.get("TransactionCurrency", ""),
            "pricing_date": str(header.get("PricingDate", "")),
            "sales_organization": header.get("SalesOrganization", ""),
            "pricing_procedure": header.get("SDPricingProcedure", ""),
            "items": [
                {
                    "item_number": item.get("SalesOrderItem", ""),
                    "product": item.get("Product", ""),
                    "quantity": float(item.get("RequestedQuantity", 0)),
                    "net_amount": float(item.get("NetAmount", 0)),
                    "currency": item.get("TransactionCurrency", ""),
                    "profit_center": item.get("ProfitCenter", ""),
                    "plant": item.get("Plant", ""),
                }
                for item in items
            ],
        }
        logger.info(
            "M1.achieved: sales order context retrieved for order %s",
            sales_order_id,
        )
        return order_data

    return get_sales_order_context
