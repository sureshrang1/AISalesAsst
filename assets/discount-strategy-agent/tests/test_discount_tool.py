"""Unit tests for generate_discount_scenarios tool (pure Python)."""
import pytest

from tools.discount_tool import generate_discount_scenarios


def test_generates_three_scenarios(add_agent_to_path):
    result = generate_discount_scenarios.invoke({
        "net_amount": 50000.0,
        "max_discount_pct": 15.0,
        "currency": "EUR",
        "cost_amount": 30000.0,
    })
    assert len(result) == 3


def test_scenario_names(add_agent_to_path):
    result = generate_discount_scenarios.invoke({
        "net_amount": 50000.0,
        "max_discount_pct": 15.0,
        "currency": "EUR",
        "cost_amount": 30000.0,
    })
    names = [s["scenario"] for s in result]
    assert names == ["conservative", "moderate", "aggressive"]


def test_conservative_is_25_percent_of_headroom(add_agent_to_path):
    result = generate_discount_scenarios.invoke({
        "net_amount": 50000.0,
        "max_discount_pct": 20.0,
        "currency": "EUR",
        "cost_amount": 30000.0,
    })
    conservative = next(s for s in result if s["scenario"] == "conservative")
    assert conservative["discount_pct"] == pytest.approx(5.0, abs=0.01)


def test_aggressive_uses_full_headroom(add_agent_to_path):
    result = generate_discount_scenarios.invoke({
        "net_amount": 50000.0,
        "max_discount_pct": 20.0,
        "currency": "EUR",
        "cost_amount": 30000.0,
    })
    aggressive = next(s for s in result if s["scenario"] == "aggressive")
    assert aggressive["discount_pct"] == pytest.approx(20.0, abs=0.01)


def test_resulting_net_is_reduced(add_agent_to_path):
    result = generate_discount_scenarios.invoke({
        "net_amount": 50000.0,
        "max_discount_pct": 10.0,
        "currency": "EUR",
        "cost_amount": 30000.0,
    })
    for scenario in result:
        assert scenario["resulting_net"] < 50000.0


def test_scenario_structure(add_agent_to_path):
    result = generate_discount_scenarios.invoke({
        "net_amount": 50000.0,
        "max_discount_pct": 10.0,
        "currency": "EUR",
        "cost_amount": 30000.0,
    })
    s = result[0]
    assert "scenario" in s
    assert "discount_pct" in s
    assert "discount_amount" in s
    assert "resulting_net" in s
    assert "resulting_margin_pct" in s
    assert "discount_amount_currency" in s


def test_zero_headroom_produces_zero_discounts(add_agent_to_path):
    result = generate_discount_scenarios.invoke({
        "net_amount": 50000.0,
        "max_discount_pct": 0.0,
        "currency": "EUR",
        "cost_amount": 40000.0,
    })
    for scenario in result:
        assert scenario["discount_pct"] == 0.0
        assert scenario["discount_amount"] == 0.0


def test_raises_on_zero_net_amount(add_agent_to_path):
    with pytest.raises(ValueError, match="net_amount must be greater than zero"):
        generate_discount_scenarios.invoke({
            "net_amount": 0.0,
            "max_discount_pct": 10.0,
            "currency": "EUR",
            "cost_amount": 0.0,
        })


def test_currency_preserved_in_amounts(add_agent_to_path):
    result = generate_discount_scenarios.invoke({
        "net_amount": 50000.0,
        "max_discount_pct": 10.0,
        "currency": "USD",
        "cost_amount": 30000.0,
    })
    for s in result:
        assert s["discount_amount_currency"] == "USD"
        assert s["resulting_net_currency"] == "USD"
