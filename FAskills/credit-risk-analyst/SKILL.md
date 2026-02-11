---
name: credit-risk-analyst
description: Institutional-grade credit risk committee simulation. Uses Python-based stress testing (DFAST proxy) and regulatory capital analysis (Basel III proxy) to assign internal credit ratings. Dispatches 5 specialist agents (CRO, Regulator, Quant, Auditor, Macro).
version: 1.0.0
---

# Credit Risk Analyst Skill

## Quick Reference

```
/credit-risk COIN          # Full Committee Analysis
/credit-risk MSTR --score  # Quick Risk Score & Ratios
```

---

## ORCHESTRATION OVERVIEW

```
┌─────────────────────────────────────────────────────────────┐
│  USER: /credit-risk {TICKER}                                │
├─────────────────────────────────────────────────────────────┤
│  1. [DISCOVER] - Risk Data Collection                       │
│     ├─> Financials (15y history for cycle analysis)         │
│     ├─> News (Litigation, Default, Regulation focus)        │
│     └─> Rates & Macro context                               │
├─────────────────────────────────────────────────────────────┤
│  2. [PROCESS] - The Risk Engine (Python)                    │
│     ├─> Stress Tests (Rev -25%, Margins -500bps, Rates +2%) │
│     ├─> Regulatory Calc (CET1 Proxy, SA-CCR Proxy)          │
│     ├─> Liquidity Check (LCR Proxy)                         │
│     └─> Forensics (Beneish M-Score, Altman Z-Score)         │
├─────────────────────────────────────────────────────────────┤
│  3. [IMPLEMENT] - Committee Dispatch (Parallel)             │
│     ├─> CRO (Chairman)                                      │
│     ├─> Regulator (Basel/Capital)                           │
│     ├─> Quant (Stress Testing)                              │
│     ├─> Auditor (Forensics)                                 │
│     └─> Macro Strategist (Geopolitics)                      │
├─────────────────────────────────────────────────────────────┤
│  4. [REFLECT] - The Credit Memo                             │
│     ├─> Internal Credit Rating (AAA - CCC)                  │
│     ├─> Go / No-Go Decision                                 │
│     └─> Risk Factors Summary                                │
└─────────────────────────────────────────────────────────────┘
```

---

## STEP 1: DATA COLLECTION ([DISCOVER])

### 1.1 Financial Data Sequence

```python
# Extended history for stress testing base
get_income_statements(ticker="{TICKER}", period="annual", limit=15)
get_balance_sheets(ticker="{TICKER}", period="annual", limit=15)
get_cash_flows(ticker="{TICKER}", period="annual", limit=15)
get_financial_metrics(ticker="{TICKER}", period="ttm", limit=4)
get_company_facts(ticker="{TICKER}")
get_prices(ticker="{TICKER}", start_date="{TWO_YEARS_AGO}", end_date="{TODAY}")
```

### 1.2 Risk-Specific Context

```python
# Regulatory & Legal checks
search_news(query="{TICKER} lawsuit investigation sec doj regulatory fine", ticker="{TICKER}", max_age_days=90)

# Credit specific news
search_finance(query="{TICKER} credit rating downgrade default risk debt restructuring", ticker="{TICKER}")

# Macro context (if API available, otherwise via search)
search_news(query="{TICKER} supply chain geopolitical risk china trade war", ticker="{TICKER}", max_age_days=30)
```

---

## STEP 2: THE RISK ENGINE ([PROCESS])

Run the Python logic to generate the "Committee Pack".

```python
from processing.orchestrator import run_analysis, format_for_expert

# Run full pipeline with Risk Engine enabled
result = run_analysis(
    ticker="{TICKER}",
    income_statements=income_statements,
    balance_sheets=balance_sheets,
    cash_flows=cash_flows,
    metrics=metrics,
    price_data=price_data,
    company_facts=company_facts
)

# Generate specialized contexts
cro_context = format_for_expert(result, "cro")
regulator_context = format_for_expert(result, "regulator")
quant_context = format_for_expert(result, "quant")
auditor_context = format_for_expert(result, "auditor")
macro_context = format_for_expert(result, "macro")
```

---

## STEP 3: COMMITTEE DISPATCH ([IMPLEMENT])

Dispatch the 5 specialized risk officers.

```javascript
// PARALLEL DISPATCH
Task({
  subagent_type: "general-purpose",
  description: "Chief Risk Officer Analysis",
  prompt: load_template("experts/cro.md", {
      TICKER: "{TICKER}",
      COMPANY_NAME: "{COMPANY_NAME}",
      current_price: "{PRICE}",
      market_cap: "{MCAP}",
      cro_context: cro_context,
      risk_engine_context: result.to_llm_context()
  })
})

Task({
  subagent_type: "general-purpose",
  description: "Regulatory Capital Assessment",
  prompt: load_template("experts/regulator.md", {
      TICKER: "{TICKER}",
      COMPANY_NAME: "{COMPANY_NAME}",
      regulator_context: regulator_context
  })
})

Task({
  subagent_type: "general-purpose",
  description: "Quantitative Stress Test",
  prompt: load_template("experts/quant.md", {
      TICKER: "{TICKER}",
      COMPANY_NAME: "{COMPANY_NAME}",
      quant_context: quant_context,
      risk_engine_context: result.to_llm_context()
  })
})

Task({
  subagent_type: "general-purpose",
  description: "Forensic Audit",
  prompt: load_template("experts/auditor.md", {
      TICKER: "{TICKER}",
      COMPANY_NAME: "{COMPANY_NAME}",
      auditor_context: auditor_context
  })
})

Task({
  subagent_type: "general-purpose",
  description: "Macro Strategy",
  prompt: load_template("experts/macro.md", {
      TICKER: "{TICKER}",
      COMPANY_NAME: "{COMPANY_NAME}",
      macro_context: macro_context
  })
})
```

---

## STEP 4: CONSOLIDATION ([REFLECT])

Synthesize the "Credit Memo".

### 4.1 Output Structure

```markdown
# Credit Risk Memo: {Company Name} ({TICKER})
**Date:** {DATE}
**Internal Rating:** [AAA to CCC]
**Decision:** [APPROVE / DENY / WATCHLIST]

## Executive Summary (CRO)
> [CRO's summary]

## Risk Engine Dashboard
| Metric | Value | Flag |
|--------|-------|------|
| Stress Test (Severe) | {Pass/Fail} | {Details} |
| CET1 Proxy | {X}% | {Status} |
| Beneish M-Score | {X} | {Flag} |
| Altman Z-Score | {X} | {Zone} |

## Committee Findings
### Regulatory & Capital
[Regulator findings]

### Stress Testing
[Quant findings]

### Forensic Audit
[Auditor findings]

### Macro/Geopolitical
[Macro findings]

## Recommendation Rationale
[Synthesis of why the decision was made]
```
