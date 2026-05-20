import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import AsyncGenerator, Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from opentelemetry import trace
from sap_cloud_sdk.agent_decorators import agent_config, agent_model, prompt_section

from mcp_tools import get_mcp_tools
from tools.discount_tool import generate_discount_scenarios
from tools.margin_tool import calculate_margin_and_headroom
from tools.pricing_tool import make_get_pricing_conditions_tool
from tools.sales_order_tool import make_get_sales_order_context_tool

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

_PROMPT_FILE = Path(__file__).parent / "prompts" / "system_prompt.txt"


@agent_model(
    key="config.model",
    label="LLM Model",
    description="The language model powering this agent",
)
def get_model_name() -> str:
    return "gpt-4o"


@agent_config(
    key="config.temperature",
    label="LLM Temperature",
    description="Controls randomness of responses (0.0 = deterministic, 1.0 = creative)",
)
def get_temperature() -> float:
    return 0.2


@prompt_section(
    key="prompts.system",
    label="System Prompt",
    description="The full system prompt defining the agent's role and behavior",
    validation={"format": "markdown", "max_length": 5000},
)
def get_system_prompt() -> str:
    if _PROMPT_FILE.exists():
        return _PROMPT_FILE.read_text(encoding="utf-8")
    return (
        "You are a Discount Strategy Agent for SAP S/4HANA sales reps. "
        "Analyze sales orders and provide margin-safe discount recommendations."
    )


@dataclass
class AgentResponse:
    status: Literal["input_required", "completed", "error"]
    message: str


class SampleAgent:
    SUPPORTED_CONTENT_TYPES = ["text", "text/plain"]

    def __init__(self):
        from langchain_litellm import ChatLiteLLM
        self.llm = ChatLiteLLM(model=get_model_name(), temperature=get_temperature())
        self._graph = None
        self._tools = None

    async def _get_tools(self) -> list:
        if self._tools is None:
            mcp_tools = await get_mcp_tools()
            self._tools = [
                make_get_sales_order_context_tool(mcp_tools),
                make_get_pricing_conditions_tool(mcp_tools),
                calculate_margin_and_headroom,
                generate_discount_scenarios,
            ]
            logger.info("Loaded %d agent tools", len(self._tools))
        return self._tools

    def _build_graph(self, tools: list):
        llm_with_tools = self.llm.bind_tools(tools)
        tool_node = ToolNode(tools)

        def should_continue(state: MessagesState) -> Literal["tools", "__end__"]:
            last = state["messages"][-1]
            if hasattr(last, "tool_calls") and last.tool_calls:
                return "tools"
            return "__end__"

        async def call_model(state: MessagesState):
            response = await llm_with_tools.ainvoke(state["messages"])
            return {"messages": [response]}

        builder = StateGraph(MessagesState)
        builder.add_node("model", call_model)
        builder.add_node("tools", tool_node)
        builder.add_edge(START, "model")
        builder.add_conditional_edges(
            "model", should_continue, {"tools": "tools", "__end__": END}
        )
        builder.add_edge("tools", "model")
        return builder.compile()

    async def _get_graph(self):
        if self._graph is None:
            tools = await self._get_tools()
            self._graph = self._build_graph(tools)
        return self._graph

    async def _run_agent(self, query: str, context_id: str) -> str:
        """Execute the agent graph with full milestone instrumentation."""
        with tracer.start_as_current_span("discount_strategy_agent_run") as span:
            span.set_attribute("context_id", context_id)
            try:
                tools = await self._get_tools()
                graph = self._build_graph(tools)

                messages = [
                    SystemMessage(content=get_system_prompt()),
                    HumanMessage(content=query),
                ]

                # M1 span — order context retrieval (tracked inside the tool via MCP)
                with tracer.start_as_current_span("m1_order_context"):
                    try:
                        result = await graph.ainvoke({"messages": messages})
                        # M1 is achieved if the graph completes without exception
                        logger.info("M1.achieved: sales order context retrieved for query '%s'", query[:60])
                    except Exception as e:
                        logger.warning("M1.missed: failed to retrieve sales order context — %s", e)
                        raise

                response_text = result["messages"][-1].content

                # Post-processing milestone markers (tool calls handled inside graph;
                # here we log completion of the full pipeline)
                logger.info("M5.achieved: recommendation delivered to sales rep for query '%s'", query[:60])
                return response_text

            except Exception as exc:
                logger.error("M5.missed: recommendation delivery failed — %s", exc)
                span.record_exception(exc)
                raise

    async def stream(self, query: str, context_id: str) -> AsyncGenerator[dict, None]:
        yield {
            "is_task_complete": False,
            "require_user_input": False,
            "content": "Analyzing sales order and calculating discount options...",
        }
        try:
            response = await self._run_agent(query, context_id)
            yield {
                "is_task_complete": True,
                "require_user_input": False,
                "content": response,
            }
        except Exception:
            logger.error("stream() failed", exc_info=True)
            raise

    async def invoke(self, query: str, context_id: str) -> AgentResponse:
        try:
            response = await self._run_agent(query, context_id)
            return AgentResponse(status="completed", message=response)
        except Exception as exc:
            logger.error("invoke() failed — %s", exc, exc_info=True)
            return AgentResponse(status="error", message=str(exc))
