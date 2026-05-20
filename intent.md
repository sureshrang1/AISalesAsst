# Discount Strategy Suggestion Agent

AI-powered discount strategy suggestion agent for SAP S/4HANA SD

## Business Challenge

Sales representatives lack real-time, margin-aware discount guidance when handling customer orders in SAP S/4HANA SD. They rely on static price lists and manual calculations, risking margin erosion or lost deals. An AI agent should analyze open sales orders, pricing condition records, and margin targets, then provide contextualized discount recommendations directly to sales reps.

## Key Milestones

1. **Order Context Retrieved** — Agent fetches customer sales order header and line items from SAP S/4HANA SD via MCP
2. **Pricing Conditions Analyzed** — Agent reads applicable pricing condition records and discount types for the customer/material combination
3. **Margin Target Evaluated** — Agent calculates current margin and compares against target thresholds
4. **Discount Recommendation Generated** — Agent produces a ranked set of discount options with margin impact for each
5. **Recommendation Delivered** — Sales rep receives contextualized advice with justification and a suggested next action

## Business Architecture (RBA)

### End-to-End Process
Lead to Cash Standard B2B

### Process Hierarchy
```
Lead to Cash Standard B2B
└── Plan to Optimize Marketing and Sales
    └── Plan prices and promotions (BPS-359_002)
        └── Plan and define sales prices
```

### Summary
The agent maps to the Lead to Cash E2E process, specifically the "Plan prices and promotions" sub-process where AI dynamically evaluates pricing conditions and margin targets to advise sales reps on optimal discount strategies.

## Fit Gap Analysis

| Requirement | Standard asset(s) found | API ORD ID | MCP Server ORD ID | Gap? | Notes |
|---|---|---|---|---|---|
| Read sales order header & items | SAP S/4HANA Cloud — Sales Order (A2X) | `sap.s4:apiResource:CE_SALESORDER_0001:v1` | `sap.s4:apiResource:CE_SALESORDER_0001_MCP:v1` ✓ | No | MCP server available |
| Read pricing condition records | SAP S/4HANA — Condition Record for Pricing in Sales | `sap.s4:apiResource:API_SLSPRICINGCONDITIONRECORD_SRV:v1` | — | No | OData API available; no MCP, use direct OData |
| Read condition types & tables | SAP S/4HANA — Condition Type/Table for Pricing | `sap.s4:apiResource:API_SLSPRICINGCONDITIONTYPE_SRV:v1` | — | No | OData API available |
| Margin target evaluation & AI discount recommendation | No standard SAP product covers AI-powered discount advisory | — | — | **Yes** | Custom AI agent required; Price f(x) offers optimization but not agent-style advisory |
| Simulate discount impact on order | SAP S/4HANA — Sales Order Simulate (A2X) | `sap.s4:apiResource:CE_SALESORDERSIMULATION_0001:v1` | — | No | OData simulation API available |

### Key Findings
- Sales Order MCP server (`CE_SALESORDER_0001_MCP:v1`) is available and covers order retrieval natively
- Pricing condition record APIs are available via OData but lack a dedicated MCP server; the agent will call them directly
- AI-powered margin-aware discount recommendation is a confirmed gap — no standard SAP product delivers contextual advisory in an agent model
- Price f(x) and SAP S/4HANA cover price planning but are not agentic advisory tools for sales reps
- Sales Order Simulation API enables the agent to pre-compute the margin impact of a proposed discount before presenting it

## Recommendations

### AI Discount Strategy Agent on SAP BTP

#### Executive Summary
Pro-code Python AI agent on BTP calling S/4HANA SD APIs for margin-safe discount advice.

#### Recommended Solution
Build a Python-based A2A AI agent deployed on SAP BTP AI Core. The agent uses the Sales Order MCP server (`CE_SALESORDER_0001_MCP:v1`) to retrieve order context, calls the Pricing Conditions OData API to read applicable discounts, invokes the Sales Order Simulation API to model margin impact, and uses an LLM to rank and explain discount options to sales reps in natural language.

#### Recommended solution category
AI Agent

#### Intent fit
88%
