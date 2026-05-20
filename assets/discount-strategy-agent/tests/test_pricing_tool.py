"""Unit tests for get_pricing_conditions tool."""
import pytest
from unittest.mock import AsyncMock, MagicMock

from tools.pricing_tool import make_get_pricing_conditions_tool


def _pricing_element_response():
    return {
        "value": [
            {
                "SalesOrder": "0000001234",
                "SalesOrderItem": "000010",
                "ConditionType": "PR00",
                "PriceElementDescription": "Price",
                "ConditionRateAmount": 300.00,
                "ConditionRateRatio": None,
                "ConditionAmount": 30000.00,
                "ConditionBaseAmount": 30000.00,
                "TransactionCurrency": "EUR",
                "ConditionClass": "B",
                "ConditionInactiveReason": None,
                "ConditionIsManuallyChanged": False,
            },
            {
                "SalesOrder": "0000001234",
                "SalesOrderItem": "000010",
                "ConditionType": "K007",
                "PriceElementDescription": "Customer Discount",
                "ConditionRateAmount": None,
                "ConditionRateRatio": -5.0,
                "ConditionAmount": -1500.00,
                "ConditionBaseAmount": 30000.00,
                "TransactionCurrency": "EUR",
                "ConditionClass": "A",
                "ConditionInactiveReason": None,
                "ConditionIsManuallyChanged": False,
            },
        ]
    }


def _make_item_pricing_tool():
    t = MagicMock()
    t.name = "list_salesorderitempricingelement_for_sap_self"
    t.ainvoke = AsyncMock(return_value=_pricing_element_response())
    return t


def _make_header_pricing_tool():
    t = MagicMock()
    t.name = "list_salesorderpricingelement_for_sap_self"
    t.ainvoke = AsyncMock(return_value=_pricing_element_response())
    return t


@pytest.mark.asyncio
async def test_get_pricing_conditions_item_level(add_agent_to_path):
    mcp_tools = [_make_item_pricing_tool()]
    tool = make_get_pricing_conditions_tool(mcp_tools)
    result = await tool.ainvoke({"sales_order_id": "0000001234", "sales_order_item": "000010"})

    assert isinstance(result, list)
    assert len(result) == 2


@pytest.mark.asyncio
async def test_get_pricing_conditions_header_level(add_agent_to_path):
    mcp_tools = [_make_header_pricing_tool()]
    tool = make_get_pricing_conditions_tool(mcp_tools)
    result = await tool.ainvoke({"sales_order_id": "0000001234", "sales_order_item": ""})

    assert isinstance(result, list)
    assert len(result) == 2


@pytest.mark.asyncio
async def test_get_pricing_conditions_structure(add_agent_to_path):
    mcp_tools = [_make_item_pricing_tool()]
    tool = make_get_pricing_conditions_tool(mcp_tools)
    result = await tool.ainvoke({"sales_order_id": "0000001234", "sales_order_item": "000010"})

    cond = result[0]
    assert "condition_type" in cond
    assert "description" in cond
    assert "rate_amount" in cond
    assert "condition_amount" in cond
    assert "condition_class" in cond
    assert "currency" in cond


@pytest.mark.asyncio
async def test_get_pricing_conditions_filters_inactive(add_agent_to_path):
    """Conditions with an inactive reason should be filtered out."""
    inactive_response = {
        "value": [
            {
                "SalesOrder": "0000001234",
                "SalesOrderItem": "000010",
                "ConditionType": "K007",
                "PriceElementDescription": "Inactive Discount",
                "ConditionRateAmount": None,
                "ConditionRateRatio": -10.0,
                "ConditionAmount": -3000.00,
                "ConditionBaseAmount": 30000.00,
                "TransactionCurrency": "EUR",
                "ConditionClass": "A",
                "ConditionInactiveReason": "U",  # inactive
            }
        ]
    }
    t = MagicMock()
    t.name = "list_salesorderitempricingelement_for_sap_self"
    t.ainvoke = AsyncMock(return_value=inactive_response)
    tool = make_get_pricing_conditions_tool([t])
    result = await tool.ainvoke({"sales_order_id": "0000001234", "sales_order_item": "000010"})
    assert result == []


@pytest.mark.asyncio
async def test_get_pricing_conditions_raises_when_tools_missing(add_agent_to_path):
    tool = make_get_pricing_conditions_tool([])
    with pytest.raises(ValueError, match="pricing element MCP tool not available"):
        await tool.ainvoke({"sales_order_id": "0000001234", "sales_order_item": "000010"})
