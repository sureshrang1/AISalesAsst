"""Unit tests for get_sales_order_context tool."""
import json
import pytest
from unittest.mock import AsyncMock, MagicMock

from tools.sales_order_tool import make_get_sales_order_context_tool


def _make_mock_mcp_tools():
    """Build minimal mock MCP tools for the sales order context."""
    header_response = {
        "SalesOrder": "0000001234",
        "SoldToParty": "CUST-0001",
        "TotalNetAmount": 50000.00,
        "TransactionCurrency": "EUR",
        "PricingDate": "2026-05-20",
        "SDPricingProcedure": "RVAA01",
        "SalesOrganization": "1000",
    }
    items_response = {
        "value": [
            {
                "SalesOrder": "0000001234",
                "SalesOrderItem": "000010",
                "Product": "PROD-ALPHA-001",
                "RequestedQuantity": 100.0,
                "NetAmount": 30000.00,
                "TransactionCurrency": "EUR",
                "ProfitCenter": "PC-SALES-01",
                "Plant": "1000",
            },
            {
                "SalesOrder": "0000001234",
                "SalesOrderItem": "000020",
                "Product": "PROD-BETA-002",
                "RequestedQuantity": 50.0,
                "NetAmount": 20000.00,
                "TransactionCurrency": "EUR",
                "ProfitCenter": "PC-SALES-01",
                "Plant": "1000",
            },
        ]
    }

    header_tool = MagicMock()
    header_tool.name = "get_salesorder_for_sap_self"
    header_tool.ainvoke = AsyncMock(return_value=header_response)

    items_tool = MagicMock()
    items_tool.name = "list_salesorderitem_for_sap_self"
    items_tool.ainvoke = AsyncMock(return_value=items_response)

    return [header_tool, items_tool]


@pytest.mark.asyncio
async def test_get_sales_order_context_returns_expected_keys(add_agent_to_path):
    mcp_tools = _make_mock_mcp_tools()
    tool = make_get_sales_order_context_tool(mcp_tools)
    result = await tool.ainvoke({"sales_order_id": "0000001234"})

    assert "order_id" in result
    assert "sold_to_party" in result
    assert "total_net_amount" in result
    assert "currency" in result
    assert "pricing_date" in result
    assert "items" in result


@pytest.mark.asyncio
async def test_get_sales_order_context_values(add_agent_to_path):
    mcp_tools = _make_mock_mcp_tools()
    tool = make_get_sales_order_context_tool(mcp_tools)
    result = await tool.ainvoke({"sales_order_id": "0000001234"})

    assert result["order_id"] == "0000001234"
    assert result["sold_to_party"] == "CUST-0001"
    assert result["total_net_amount"] == 50000.00
    assert result["currency"] == "EUR"
    assert len(result["items"]) == 2


@pytest.mark.asyncio
async def test_get_sales_order_context_item_structure(add_agent_to_path):
    mcp_tools = _make_mock_mcp_tools()
    tool = make_get_sales_order_context_tool(mcp_tools)
    result = await tool.ainvoke({"sales_order_id": "0000001234"})

    item = result["items"][0]
    assert "item_number" in item
    assert "product" in item
    assert "quantity" in item
    assert "net_amount" in item
    assert "currency" in item


@pytest.mark.asyncio
async def test_get_sales_order_context_raises_when_tools_missing(add_agent_to_path):
    tool = make_get_sales_order_context_tool([])
    with pytest.raises(ValueError, match="Required Sales Order MCP tools not available"):
        await tool.ainvoke({"sales_order_id": "0000001234"})
