# Specification: discount-strategy-agent

> **Guidelines**: Read [guidelines.md](../guidelines.md) and [guidelines-agent.md](../guidelines-agent.md) before executing ANY tasks below. Follow all constraints described there throughout execution.

## Basic Setup

- [ ] Read `product-requirements-document.md` and `intent.md` for full context
- [ ] Bootstrap agent code in `assets/discount-strategy-agent/` using skill `sap-agent-bootstrap` (invoke from inside `assets/discount-strategy-agent/`, use copy commands — do NOT create files manually)
- [ ] Install dependencies, validate the agent starts and responds at `/.well-known/agent.json`

## MCP Server Integration (Path B — Existing MCP Server)

MCP Server ORD ID: `sap.s4:apiResource:CE_SALESORDER_0001_MCP:v1`
MCP spec files: `specification/discount-strategy-agent/mcp-specs/`

- [ ] Register MCP server dependency in `assets/discount-strategy-agent/asset.yaml` under `requires`:
  ```yaml
  requires:
    - name: ce-salesorder-mcp
      kind: mcp-server
      ordId: sap.s4:apiResource:CE_SALESORDER_0001_MCP:v1
  ```
- [ ] Wire MCP tool loading using `get_mcp_tools()` from `mcp_tools.py` (canonical pattern from guidelines-agent.md)
- [ ] Implement lazy tool loading in agent `__init__` — do NOT call `get_mcp_tools()` at import time
- [ ] Generate `mcp-mock.json` using `mcp-mock-config` skill — use the 4 MCP spec files in `specification/discount-strategy-agent/mcp-specs/` as input:
  - `mcp-spec-ce-salesorder-get-salesorder.json`
  - `mcp-spec-ce-salesorder-list-items.json`
  - `mcp-spec-ce-salesorder-list-item-pricing-elements.json`
  - `mcp-spec-ce-salesorder-list-header-pricing-elements.json`

## Agent Tools

Implement the following Python tool functions in `assets/discount-strategy-agent/app/tools/`:

- [ ] **`get_sales_order_context`** (`tools/sales_order_tool.py`)
  - Input: `sales_order_id: str`
  - Uses `get_salesorder_for_sap_self` (MCP) to fetch header; uses `list_salesorderitem_for_sap_self` (MCP) with `filter="SalesOrder eq '{id}'"` and `top=100`
  - Returns: dict with `order_id`, `sold_to_party`, `total_net_amount`, `currency`, `pricing_date`, `items` list

- [ ] **`get_pricing_conditions`** (`tools/pricing_tool.py`)
  - Input: `sales_order_id: str`, `sales_order_item: str | None = None`
  - If item provided: uses `list_salesorderitempricingelement_for_sap_self` (MCP) filtered by order + item
  - If no item: uses `list_salesorderpricingelement_for_sap_self` (MCP) filtered by order
  - Returns: list of condition records with `condition_type`, `description`, `rate_amount`, `rate_ratio`, `condition_amount`, `condition_class`, `currency`

- [ ] **`calculate_margin_and_headroom`** (`tools/margin_tool.py`)
  - Input: `net_amount: float`, `cost_amount: float`, `target_margin_pct: float`
  - Pure Python — no MCP needed
  - Computes current margin %, gap to target, max discount % that keeps margin >= target
  - Returns: `current_margin_pct`, `headroom_pct`, `max_discount_pct`, `margin_status` (above/below/at target)

- [ ] **`generate_discount_scenarios`** (`tools/discount_tool.py`)
  - Input: `net_amount: float`, `max_discount_pct: float`, `currency: str`, `condition_types: list[str]`
  - Pure Python — generates 3 scenarios: conservative (25% of headroom), moderate (50%), aggressive (max)
  - Returns: list of `{"scenario": str, "discount_pct": float, "discount_amount": float, "resulting_net": float, "resulting_margin_pct": float}`

## System Prompt

- [ ] Write system prompt in `assets/discount-strategy-agent/app/prompts/system_prompt.txt` with these instructions:
  - Role: You are a Discount Strategy Agent for SAP S/4HANA sales reps
  - Always retrieve live order data before generating recommendations
  - Never hallucinate prices, margins, or discount values — use only data returned by tools
  - Always set `top=100` on any tool call that accepts it to prevent context overflow
  - Present recommendations as a ranked list: conservative, moderate, aggressive
  - Explain the margin impact for each option in plain language
  - Never suggest discounts that would breach the minimum margin threshold
  - If order data is unavailable, return a clear error message — do not invent data

## Agent Core (`agent.py`)

- [ ] Define `@agent_model` for LLM selection (GPT-4o via SAP Generative AI Hub)
- [ ] Define `@agent_config` for temperature (0.2 — low temperature for deterministic financial reasoning)
- [ ] Define `@prompt_section` loading from `prompts/system_prompt.txt`
- [ ] Implement `stream()` method that delegates all business logic to `_run_agent()` helper (never instrument a generator directly)
- [ ] Implement `_run_agent()` async helper that:
  1. Loads tools via `await self._get_tools()`
  2. Builds LangGraph agent graph with tools
  3. Executes agent with user query
  4. Returns final response text

## Business Step Instrumentation (Milestones)

- [ ] Instrument `_run_agent()` with OpenTelemetry spans and structured logging for all 5 milestones:
  - **M1** — after `get_salesorder_for_sap_self` and `list_salesorderitem_for_sap_self` succeed: `logger.info("M1.achieved: sales order context retrieved for order %s", order_id)`
  - **M2** — after `list_salesorderitempricingelement_for_sap_self` or `list_salesorderpricingelement_for_sap_self` returns records: `logger.info("M2.achieved: pricing conditions retrieved, %d records found for order %s", count, order_id)`
  - **M3** — after `calculate_margin_and_headroom` completes: `logger.info("M3.achieved: margin evaluated at %.1f%%, headroom is %.1f%% for order %s", margin_pct, headroom_pct, order_id)`
  - **M4** — after `generate_discount_scenarios` produces results: `logger.info("M4.achieved: %d discount recommendations generated for order %s", count, order_id)`
  - **M5** — on final response delivery: `logger.info("M5.achieved: recommendation delivered to sales rep for order %s", order_id)`
  - Add corresponding `M[n].missed` log on any exception/failure at each step
- [ ] Use `@tracer.start_as_current_span("m1_retrieve_order_context")` (decorator form) on dedicated helper methods
- [ ] Verify `auto_instrument()` is called at top of `main.py` before any AI framework imports

## Solution Setup

- [ ] Invoke `setup-solution` skill to create `solution.yaml` and `assets/discount-strategy-agent/asset.yaml`
- [ ] Validate `solution.yaml` and `asset.yaml` are well-formed and reference `ordId: sap.s4:apiResource:CE_SALESORDER_0001_MCP:v1`

## Testing

- [ ] Ensure `conftest.py` sets `IBD_TESTING=true` and monkey-patches `mcp_tools.get_mcp_tools` with mocks from `mcp-mock.json`
- [ ] Write unit test for `get_sales_order_context` in `tests/test_sales_order_tool.py` — mock MCP; assert returned dict has expected keys
- [ ] Write unit test for `get_pricing_conditions` in `tests/test_pricing_tool.py` — mock MCP; assert condition list structure
- [ ] Write unit test for `calculate_margin_and_headroom` in `tests/test_margin_tool.py` — pure Python; test above/below/at target cases
- [ ] Write unit test for `generate_discount_scenarios` in `tests/test_discount_tool.py` — pure Python; assert 3 scenarios returned, amounts correct
- [ ] Write integration test `tests/test_agent_integration.py` — mock LLM (ChatLiteLLM) and MCP tools; call agent's `invoke()` with a sample query "What discount should I offer on order 1234?"; assert response is non-empty
- [ ] Run `pytest` from `assets/discount-strategy-agent/` (no args) — fix failures before proceeding
- [ ] Verify `grep -c "^@agent_model\|^@agent_config\|^@prompt_section" assets/discount-strategy-agent/app/agent.py` returns exactly 3
- [ ] Run `pytest` again (no args) to generate `test_report.json`
- [ ] Verify `test_report.json` exists in `assets/discount-strategy-agent/`

## Agent Evaluation

- [ ] Invoke `sap-aeval-generate-tool-schema` skill from `assets/discount-strategy-agent/` to produce `tools.json`
- [ ] Invoke `sap-aeval-generate-testcase` skill, passing `specification/discount-strategy-agent/specification.md` and `tools.json`
- [ ] Review generated test cases in `aeval/testcases/` and replace placeholder values with realistic order IDs and margin targets
