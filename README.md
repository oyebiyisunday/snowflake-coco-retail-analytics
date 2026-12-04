# Snowflake Cortex Code retail analytics

Snowflake Cortex Code (CoCo), Snowflake CoWork, Snowflake CLI, Cortex Agent, Cortex Analyst, Cortex Search, MCP, dbt Projects on Snowflake, and Streamlit in Snowflake.

Retail analytics for a ski and snowboard catalog: a profiling plugin, a cohort model, a Business Insights agent, and the screenshots below.

**Source and data.** Built by following Snowflake's hands-on lab [Build an End-to-End Application Using CoCo on Snowflake](https://www.snowflake.com/en/developers/guides/sfguide-build-end-to-end-ai-app-on-snowflake/). The retail data is **synthetic**, produced by the lab's data generator, so the figures below describe a demo dataset, not a real business.

**What this repository adds to the lab:**

- [REAL-PROJECT.md](REAL-PROJECT.md): a step-by-step runbook for rebuilding the project on your own CSV data, with least-privilege roles, resource monitors, and validation checks. I have used it to build the project on real business data in a client engagement (client data is not included here)
- `plugin/retail-analytics`: a rewritten `profile-table` skill with identifier validation (to block SQL injection), exact confirmation of key flags, and a ranked data-quality report. [proof/profile-report.md](proof/profile-report.md) shows its output on a sample of the lab data
- `proof/monthly_cohorts.sql`: the cohort model with the order-status filter corrected to match the loaded data
- `proof/`: the agent question, the SQL it ran, and its answer, run from the Snowflake CLI

The runbook uses the sample name ACME. The names in this README are the objects in the screenshots.

## Architecture

```mermaid
flowchart LR
    A[CSV files] --> B[(RAW tables<br/>customers, orders, order_items)]
    B --> C[Dynamic tables<br/>enriched orders and lines,<br/>daily metrics]
    B --> D[dbt Projects on Snowflake<br/>staging, lifetime value, cohorts]
    C --> E[Semantic view<br/>BUSINESS_ANALYTICS_SEMANTIC]
    D --> E
    E --> F[Cortex Agent<br/>BUSINESS_INSIGHTS_AGENT]
    G[Cortex Search<br/>reviews, tickets, products] --> F
    F --> H[CoWork and<br/>DATA_AGENT_RUN]
    F --> I[MCP server<br/>BUSINESS_INSIGHTS_MCP]
    C --> J[Streamlit dashboard]
    D --> J
    K[Row access policy<br/>by state] -.-> B
    K -.-> C
    L[profile-table skill and<br/>data metric functions] -.-> B
```

Solid arrows are data flow. Dotted arrows are controls: the row access policy limits what each role sees, and the profiling skill and null checks watch the raw tables.

## Screens

| Screen | What it shows | File |
|---|---|---|
| Dashboard | Customers, orders, and $5.26B revenue | [images/dashboard-summary.png](images/dashboard-summary.png) |
| Dashboard charts | Order status and revenue by category | [images/dashboard-charts.png](images/dashboard-charts.png) |
| Order size | Revenue by order size and category | [images/product-sales-by-order-size.png](images/product-sales-by-order-size.png) |
| Pipeline health | Five dynamic tables, all active | [images/pipeline-health.png](images/pipeline-health.png) |
| Interactive tables | $5.26B revenue, 1.98M customers with at least one order | [images/interactive-tables.png](images/interactive-tables.png) |
| Product analytics | Customer lifetime value, segments, and status ($4.35B from Completed and Shipped orders) | [images/product-analytics.png](images/product-analytics.png) |
| Monthly revenue | Bar chart, August–November 2026 | [images/monthly-revenue.png](images/monthly-revenue.png) |
| Agent | Same months as a CoWork table | [images/revenue-chart.png](images/revenue-chart.png) |
| Agent answer | CoWork: August is the lowest month, tools named, revenue table | [images/agent-cowork-answer.png](images/agent-cowork-answer.png) |
| August reviews | CoWork review summary for that month | [images/agent-cowork-reviews.png](images/agent-cowork-reviews.png) |
| Agent from SQL | Same question. Tools: `query_business_data`, `system_execute_sql`, `search_customer_feedback` | [images/agent-answer.png](images/agent-answer.png) |
| Agent overview | 3 sessions and token use | [images/agent-overview.png](images/agent-overview.png) |
| Evaluation | Answer correctness 0.91, logical consistency 0.81 | [images/eval-scores.png](images/eval-scores.png) |

## Results

- **10,669,345** orders, **2,000,000** customers, **25,063,074** order items
- Revenue rises from **$1.05B** in August 2026 to **$1.88B** in November 2026
- August 2026 is the lowest month: **$1,046,175,318.12** and **2,152,541** orders
- `MONTHLY_COHORTS` has **244** rows across **61** signup months. The status filter is `Completed` and `Shipped`
- Agent evaluation on a **7-question** ground-truth set: answer correctness **0.91**, logical consistency **0.81**, tool execution **1.00**. Tool selection is **0.00** because the dataset stores the question and the expected answer, not the expected tool
- Row access: the admin role sees all 10 regions. `WEST_COAST_MANAGER` sees only CA, OR, and WA

## Reading the numbers

The screens show four totals. Each comes from a different query, and none of them is an error:

| Figure | Where | What it counts |
|---|---|---|
| **$5.26B** | Dashboard, interactive tables, agent | `SUM(total_amount)` over all 10,669,345 orders. The four monthly totals add up to it |
| **$4.35B** | Product analytics | Customer lifetime value from the dbt model, which counts only `Completed` and `Shipped` orders |
| **2.00M vs 1.98M customers** | Dashboard vs interactive tables | All customers vs customers with at least one order |
| **About $10.7B** | Category and order-size charts | `SUM(line_total)` over 25,063,074 order items. The lab's data generator sets each order's total separately from its items, so item revenue does not reconcile to order revenue. On real data, the runbook's validation step checks that the two match |

The agent question in `proof/` was run as `ACCOUNTADMIN`, the lab's default. The runbook replaces it with a least-privilege project role.

## Tools

Snowflake CLI **3.29.0**, Cortex Code CLI **1.2.14**, dbt **1.9.4**.

| Tool | Name |
|---|---|
| Snowflake CoWork | Business Insights |
| Cortex Agent | `BUSINESS_INSIGHTS_AGENT` |
| Cortex Analyst | `query_business_data` on `BUSINESS_ANALYTICS_SEMANTIC` |
| Cortex Search | `search_customer_feedback` on `CUSTOMER_FEEDBACK_SEARCH`, `search_products` on `PRODUCT_SEARCH_SERVICE` |
| SQL execution | `system_execute_sql` |
| Agent run from SQL | `SNOWFLAKE.CORTEX.DATA_AGENT_RUN` |
| MCP server | `BUSINESS_INSIGHTS_MCP`: `business-insights-agent`, `revenue-analytics`, `customer-feedback-search` |
| Streamlit in Snowflake | `THE_DASHBOARD` on `HOL_WH` |
| dbt Projects on Snowflake | `AUTOMATED_INTELLIGENCE_DBT_PROJECT`, model `MONTHLY_COHORTS` |
| Dynamic tables | `ENRICHED_ORDERS`, `ENRICHED_ORDER_ITEMS`, `FACT_ORDERS`, `DAILY_BUSINESS_METRICS`, `PRODUCT_PERFORMANCE_METRICS` |
| Agent evaluation | Answer Correctness v3, Logical Consistency v3, Tool Execution Accuracy, Tool Selection Accuracy |
| Row access | `CUSTOMERS_REGION_POLICY`, role `WEST_COAST_MANAGER` |
| Profiling plugin | `retail-analytics` 1.2.0, skill `profile-table` |

The agent reply, the SQL, and the cohort model are in `proof/`. The plugin is in `plugin/retail-analytics/`.
