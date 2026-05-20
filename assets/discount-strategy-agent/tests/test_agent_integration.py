"""Integration test: end-to-end agent flow with mocked LLM and MCP tools."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from langchain_core.messages import AIMessage


def _make_llm_response(content: str) -> AIMessage:
    """Return a real AIMessage (required by LangGraph MessagesState)."""
    return AIMessage(content=content)


@pytest.mark.asyncio
async def test_agent_invoke_returns_non_empty_response(add_agent_to_path):
    """Agent invoke() should return a non-empty completed response when LLM is mocked."""
    from agent import SampleAgent, AgentResponse

    response_content = (
        "Based on the sales order analysis:\n\n"
        "Current order total: EUR 50,000 | Current margin: 40%\n\n"
        "Discount options:\n"
        "1. Conservative (3.75%): 1,875 discount -> 48,125 net, 37.7% margin\n"
        "2. Moderate (7.5%): 3,750 discount -> 46,250 net, 35.1% margin\n"
        "3. Aggressive (15%): 7,500 discount -> 42,500 net, 29.4% margin\n\n"
        "Recommendation: The moderate option balances competitiveness with margin health."
    )

    mock_llm = MagicMock()
    mock_llm.bind_tools = MagicMock(
        return_value=MagicMock(
            ainvoke=AsyncMock(return_value=_make_llm_response(response_content))
        )
    )

    with patch("agent.get_mcp_tools", new_callable=AsyncMock) as mock_get_mcp_tools:
        mock_get_mcp_tools.return_value = []

        agent = SampleAgent()
        agent.llm = mock_llm

        result = await agent.invoke(
            "What discount should I offer on order 0000001234?",
            context_id="test-context-001",
        )

    assert isinstance(result, AgentResponse)
    assert result.status == "completed"
    assert result.message
    assert len(result.message) > 10


@pytest.mark.asyncio
async def test_agent_stream_yields_processing_then_complete(add_agent_to_path):
    """stream() should yield a processing chunk followed by a completion chunk."""
    from agent import SampleAgent

    response_content = "Here are your discount recommendations for order 0000001234."
    mock_llm = MagicMock()
    mock_llm.bind_tools = MagicMock(
        return_value=MagicMock(
            ainvoke=AsyncMock(return_value=_make_llm_response(response_content))
        )
    )

    with patch("agent.get_mcp_tools", new_callable=AsyncMock) as mock_get_mcp_tools:
        mock_get_mcp_tools.return_value = []

        agent = SampleAgent()
        agent.llm = mock_llm

        chunks = []
        async for chunk in agent.stream(
            "What discount should I offer on order 0000001234?",
            context_id="test-context-002",
        ):
            chunks.append(chunk)

    assert len(chunks) >= 2
    assert chunks[0]["is_task_complete"] is False
    assert chunks[-1]["is_task_complete"] is True
    assert chunks[-1]["content"]


@pytest.mark.asyncio
async def test_agent_returns_error_status_on_exception(add_agent_to_path):
    """invoke() should return status='error' when the LLM raises."""
    from agent import SampleAgent

    mock_llm = MagicMock()
    mock_llm.bind_tools = MagicMock(
        return_value=MagicMock(
            ainvoke=AsyncMock(side_effect=RuntimeError("LLM unavailable"))
        )
    )

    with patch("agent.get_mcp_tools", new_callable=AsyncMock) as mock_get_mcp_tools:
        mock_get_mcp_tools.return_value = []

        agent = SampleAgent()
        agent.llm = mock_llm

        result = await agent.invoke("Analyze order 0000001234", context_id="test-err")

    assert result.status == "error"
    assert "LLM unavailable" in result.message
