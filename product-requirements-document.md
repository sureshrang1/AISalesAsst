# Product Requirements Document (PRD)

**Title:** Discount Strategy Suggestion Agent  
**Date:** 2026-05-20  
**Owner:** Sales Operations  
**Solution Category:** AI Agent

---

## Product Purpose & Value Proposition

**Elevator Pitch:**  
Sales reps today guess their way to a discount, risking margin erosion or losing the deal. This agent reads the live order, pricing conditions, and margin targets directly from SAP S/4HANA SD, then instantly tells the rep which discount to offer and why — keeping margin intact while closing more deals.

**Business Need:**  
No standard SAP tool provides real-time, AI-driven discount advisory per order. Sales reps rely on static price lists, manual margin calculations, and gut instinct. The result is inconsistent discounting, missed margin targets, and slower deal cycles.

**Expected Value:**  
- Reduced margin leakage through guardrail-enforced discount recommendations  
- Faster deal closure through instant, contextualised guidance  
- Consistent discount policy application across the sales team

**Product Objectives (Prioritized):**
1. Deliver margin-safe discount recommendations for any open sales order in under 10 seconds
2. Ground every recommendation in live SAP S/4HANA SD pricing data (no stale caches)
3. Explain each recommendation in natural language so reps can justify it to customers

---

## Requirements

### Must-Have Requirements

**R1: Sales Order Context Retrieval**
- **User Story:** As a sales rep, I need the agent to automatically retrieve my open order details so I don't have to re-enter data.
- **Acceptance Criteria:**
  - Given a sales order ID, when the agent is invoked, then it retrieves order header, line items, customer, and net value via the Sales Order MCP server.
- **Priority Rank:** 1

**R2: Pricing Condition Analysis**
- **User Story:** As a sales rep, I need the agent to read applicable pricing condition records so recommendations reflect actual price agreements.
- **Acceptance Criteria:**
  - Given an order and customer/material combination, when analysed, then all relevant condition records (price, discount, surcharge) are retrieved and presented.
- **Priority Rank:** 2

**R3: Margin Target Evaluation**
- **User Story:** As a sales rep, I need the agent to calculate the current margin and compare it against a target threshold so I know the margin headroom before negotiating.
- **Acceptance Criteria:**
  - Given order net value and cost data, when evaluated, then the agent computes current margin % and identifies the maximum allowable discount to stay above the target margin.
- **Priority Rank:** 3

**R4: Discount Recommendation Generation**
- **User Story:** As a sales rep, I need a ranked list of discount options with their margin impacts so I can choose the right offer.
- **Acceptance Criteria:**
  - Given margin headroom and pricing conditions, when the agent generates recommendations, then it returns at least two discount scenarios, each with percentage, resulting margin, and a natural-language rationale.
- **Priority Rank:** 4

**R5: Simulation-Backed Validation**
- **User Story:** As a sales rep, I need the agent to simulate the discount on the actual order so the numbers I see are accurate.
- **Acceptance Criteria:**
  - Given a proposed discount, when the agent simulates it via the Sales Order Simulation API, then the returned simulated net amount and margin are reflected in the recommendation output.
- **Priority Rank:** 5

---

## Solution Architecture

**Architecture Overview:**  
A Python-based A2A AI agent deployed on SAP BTP AI Core. The agent uses MCP tools and OData APIs to pull live data from SAP S/4HANA SD, applies LLM reasoning to evaluate margin scenarios, and returns ranked discount recommendations.

**Key Components:**
- **Discount Strategy Agent** — Python A2A agent hosted on SAP BTP AI Core; orchestrates all tool calls and LLM reasoning
- **SAP S/4HANA SD** — Source of truth for orders, pricing conditions, and simulation results
- **SAP Generative AI Hub** — LLM inference endpoint (e.g., GPT-4o) for natural-language reasoning and recommendation generation

**Integration Points:**
- `CE_SALESORDER_0001_MCP:v1` — MCP server for Sales Order read (order header + items)
- `API_SLSPRICINGCONDITIONRECORD_SRV:v1` — OData for pricing condition records
- `API_SLSPRICINGCONDITIONTYPE_SRV:v1` — OData for condition types
- `CE_SALESORDERSIMULATION_0001:v1` — OData for discount impact simulation

### Agent Extensibility & Instrumentation

**Agent Extensibility:**
- The agent exposes extension points for: custom margin target rules, additional data sources (e.g., CRM history), and post-recommendation actions (e.g., write-back of approved discount to S/4HANA)
- Extension capabilities are declared via the agent's capability manifest to enable downstream extensions without modifying core logic

**Business Step Instrumentation:**
- Each milestone emits a structured log following the pattern: `[MILESTONE_ID].[achieved|missed]: [description]`
- Logs are forwarded to SAP BTP Application Logging Service for observability

### Automation & Agent Behaviour

**Automation Level:** Autonomous agent (read-only actions, human approves discount application)

**Actions the system performs without human approval:**
- Retrieve sales order data from SAP S/4HANA
- Read pricing condition records and condition types
- Run order simulation to compute margin impact

**Actions that require human review or approval:**
- Applying a recommended discount to the sales order (write-back is out of scope for v1)

**Model or engine used:** GPT-4o via SAP Generative AI Hub

**Tools or connectors invoked:**
- Sales Order MCP (`CE_SALESORDER_0001_MCP:v1`): read-only order data
- Pricing Condition OData (`API_SLSPRICINGCONDITIONRECORD_SRV:v1`): read-only condition records
- Condition Type OData (`API_SLSPRICINGCONDITIONTYPE_SRV:v1`): read-only condition type metadata
- Sales Order Simulation OData (`CE_SALESORDERSIMULATION_0001:v1`): read-only simulation

**Guardrails & fail-safes:**
- The agent never modifies any SAP record autonomously
- Recommendations are blocked if simulated margin falls below the configured minimum threshold
- If any API call fails, the agent returns a graceful error message rather than a hallucinated recommendation
- Confidence below threshold triggers a disclaimer in the recommendation output

---

## Milestones

### M1: Order Context Retrieved
- **Description:** Agent has successfully fetched the sales order header and line items from SAP S/4HANA SD.
- **Achieved when:** Sales Order MCP tool call returns order data without error.
- **Log on achievement:** `M1.achieved: sales order context retrieved for order {order_id}`
- **Log on miss:** `M1.missed: failed to retrieve sales order context for order {order_id}`

### M2: Pricing Conditions Analyzed
- **Description:** Agent has read all applicable pricing condition records and condition types for the customer/material combination.
- **Achieved when:** Condition record OData call returns at least one pricing record.
- **Log on achievement:** `M2.achieved: pricing conditions retrieved, {count} records found for order {order_id}`
- **Log on miss:** `M2.missed: no pricing conditions found or retrieval failed for order {order_id}`

### M3: Margin Target Evaluated
- **Description:** Agent has calculated the current margin and determined the maximum discount headroom against the target.
- **Achieved when:** Margin calculation completes and a headroom value is derived.
- **Log on achievement:** `M3.achieved: margin evaluated at {margin_pct}%, headroom is {headroom_pct}% for order {order_id}`
- **Log on miss:** `M3.missed: margin evaluation failed for order {order_id}`

### M4: Discount Recommendation Generated
- **Description:** Agent has produced a ranked list of discount options with margin impact and natural-language rationale.
- **Achieved when:** LLM returns at least two valid discount scenarios.
- **Log on achievement:** `M4.achieved: {count} discount recommendations generated for order {order_id}`
- **Log on miss:** `M4.missed: discount recommendation generation failed for order {order_id}`

### M5: Recommendation Delivered
- **Description:** Final recommendation with simulation-validated figures is returned to the sales rep.
- **Achieved when:** Agent returns the final structured response to the caller.
- **Log on achievement:** `M5.achieved: recommendation delivered to sales rep for order {order_id}`
- **Log on miss:** `M5.missed: recommendation delivery failed for order {order_id}`
