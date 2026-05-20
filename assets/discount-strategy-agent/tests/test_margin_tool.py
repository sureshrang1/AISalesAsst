"""Unit tests for calculate_margin_and_headroom tool (pure Python)."""
import pytest

from tools.margin_tool import calculate_margin_and_headroom


def test_margin_above_target(add_agent_to_path):
    result = calculate_margin_and_headroom.invoke({
        "net_amount": 50000.0,
        "cost_amount": 30000.0,
        "target_margin_pct": 25.0,
    })
    assert result["current_margin_pct"] == pytest.approx(40.0, abs=0.01)
    assert result["margin_status"] == "above_target"
    assert result["headroom_pct"] == pytest.approx(15.0, abs=0.01)
    assert result["max_discount_pct"] > 0


def test_margin_below_target(add_agent_to_path):
    result = calculate_margin_and_headroom.invoke({
        "net_amount": 50000.0,
        "cost_amount": 42000.0,
        "target_margin_pct": 25.0,
    })
    assert result["margin_status"] == "below_target"
    assert result["headroom_pct"] == 0.0
    assert result["max_discount_pct"] == 0.0


def test_margin_at_target(add_agent_to_path):
    # Cost = 37500, net = 50000 => margin = 25%
    result = calculate_margin_and_headroom.invoke({
        "net_amount": 50000.0,
        "cost_amount": 37500.0,
        "target_margin_pct": 25.0,
    })
    assert result["margin_status"] == "at_target"
    assert result["headroom_pct"] == pytest.approx(0.0, abs=0.01)


def test_margin_zero_cost(add_agent_to_path):
    result = calculate_margin_and_headroom.invoke({
        "net_amount": 50000.0,
        "cost_amount": 0.0,
        "target_margin_pct": 25.0,
    })
    assert result["current_margin_pct"] == pytest.approx(100.0, abs=0.01)
    assert result["margin_status"] == "above_target"


def test_margin_raises_on_zero_net(add_agent_to_path):
    with pytest.raises(ValueError, match="net_amount must be greater than zero"):
        calculate_margin_and_headroom.invoke({
            "net_amount": 0.0,
            "cost_amount": 1000.0,
            "target_margin_pct": 25.0,
        })


def test_margin_raises_on_negative_cost(add_agent_to_path):
    with pytest.raises(ValueError, match="cost_amount cannot be negative"):
        calculate_margin_and_headroom.invoke({
            "net_amount": 50000.0,
            "cost_amount": -1000.0,
            "target_margin_pct": 25.0,
        })


def test_margin_max_discount_calculation(add_agent_to_path):
    """Max discount should bring margin to exactly target."""
    result = calculate_margin_and_headroom.invoke({
        "net_amount": 100.0,
        "cost_amount": 60.0,
        "target_margin_pct": 20.0,
    })
    # Current margin = 40%, target = 20%
    # Min net = 60 / 0.8 = 75, max discount = 25 => 25%
    assert result["max_discount_pct"] == pytest.approx(25.0, abs=0.1)
