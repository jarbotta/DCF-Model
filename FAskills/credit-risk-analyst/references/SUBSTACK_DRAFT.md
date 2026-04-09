# Building an AI Credit Committee: How I Cloned BofA's Risk Architecture

*By [Your Name]*

I just added a new "Credit Risk Analyst" to my FAskills library. But instead of just prompting an LLM to "analyze the risks," I built a **structure**.

I modeled it after the Bank of America "Risk Management Architecture" (found in their 10-K), specifically their **IMMC Framework** (Identify, Measure, Monitor, Control).

## The Problem with LLM Risk Analysis through Chat
If you ask ChatGPT "What are the risks of Apple?", you get a generic list: "Supply chain, competition, regulation."

That’s not how a bank analyzes risk. A bank has a **Credit Committee**. They have a **Quant** running stress tests. They have a **Compliance Officer** checking capital ratios. They have a **Forensic Auditor** looking for accounting tricks.

So I built that.

## The Architecture: Agents + Python

The new `credit-risk-analyst` skill doesn't just "think"; it **calculates**.

### 1. The Risk Engine (Python)
Before any AI speaks, a Python layer runs a mini-DFAST (Dodd-Frank Act Stress Test).
It takes the company's financials and shocks them:
*   **Scenario A (Severely Adverse):** Revenue drops 25%, Margins compress 500bps, Interest Rates rise 250bps.
*   **Result:** It calculates the projected Interest Coverage and Leverage Ratio *under stress*.

If a company survives this simulation, it earns the right to be analyzed by the Committee.

### 2. The Committee (Personas)
I created 5 distinct AI agents that run in parallel, each with a specific "Persona Prompt" and a distinct data pack:

*   **The CRO (Chair):** Focuses on "Responsible Growth" (BofA's mantra). Makes the final Go/No-Go decision.
*   **The Regulator:** Calculates a "Shadow CET1 Ratio" to see if the balance sheet is fortress-like or flimsy.
*   **The Quant:** obsessed with the Stress Test results. "What breaks if rates hit 7%?"
*   **The Forensic Auditor:** Runs a **Beneish M-Score** (earnings manipulation) and **Sloan Accrual Ratio**. If earnings aren't backed by cash, this agent screams.
*   **The Macro Strategist:** Looks at Geopolitics supply chains.

## Why This Matters
This is the future of Agentic AI. Not a single "Chatbot" that knows everything, but a **System of Agents** supported by **Deterministic Code**.

The Python layer handles the math (Stress Tests, Ratios), ensuring accuracy. The AI layer handles the judgment (Strategy, Management Quality, Macro Nuance).

You can try it out in the FAskills repo today.

```
/credit-risk MSTR
```

Watch the Committee fight it out.
