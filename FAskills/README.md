# FAskills

Claude Code plugins for financial analysis.

> **Disclaimer:** This tool is for educational and informational purposes only. It does not constitute financial advice, investment recommendations, or professional guidance of any kind. The analyses generated are AI-simulated perspectives and should not be used as the basis for any investment decisions. Always consult a qualified financial advisor before making investment decisions. Use at your own risk.

## Plugins

### financial-researcher (v2.0.0)

7 legendary investors analyze any stock. One command.

```
/financial-researcher AAPL          # Prompts for mode
/financial-researcher NVDA --full   # Full 7-guru analysis
/financial-researcher TSLA --quick  # Quick metrics only
```

#### Investors

| Investor | Focus |
|----------|-------|
| Warren Buffett | Moats, owner earnings, intrinsic value |
| Ben Graham | Margin of safety, asset-based valuation |
| Peter Lynch | PEG ratio, growth story |
| Cathie Wood | Disruption, TAM, 5-year vision |
| George Soros | Reflexivity, macro regime |
| Ray Dalio | Cycles, debt analysis, stress tests |
| Michael Burry | Forensics, bear case, contrarian signals |

#### Features

- **Python Processing Layer** - Pre-calculates institutional-grade metrics:
  - Piotroski F-Score (0-9 financial strength)
  - Altman Z-Score (bankruptcy prediction)
  - Beneish M-Score (earnings manipulation detection)
  - Owner Earnings, EVA, DuPont analysis

- **Output**
  - Risk matrix and key concerns
  - Full markdown report + JSON saved to `reports/`

### credit-risk-analyst (v1.0.0)

Institutional credit committee simulation. 5 specialist agents determine if a company is "Investment Grade" or "Junk."

```
/credit-risk COIN           # Full Committee Analysis
/credit-risk MSTR --score   # Quick Risk Score & Ratios
```

#### The Committee (Personas)

| Role | Focus |
|------|-------|
| **CRO (Chair)** | Holistic "Responsible Growth", final rating decision |
| **Regulator** | Basel III capital adequacy, G-SIB surcharges, SA-CCR |
| **Quant** | DFAST-style stress testing (Revenue shocks, Rates +250bps) |
| **Auditor** | Forensic accounting (Beneish M-Score, Sloan Accrual) |
| **Macro** | Geopolitical risks, supply chain, interest rate sensitivity |

#### Risk Engine Features

- **Stress Testing Module**: Projects EBITDA/Interest Coverage under "Severely Adverse" economic scenarios.
- **Regulatory Proxy**: Estimates CET1 and Leverage Ratios to gauge capital buffers.
- **Liquidity Check**: LCR Proxy (Months of cash runway).

## Installation

1. Clone this repo
2. Configure MCP servers in `.mcp.json` with your API keys:
   - `FINANCIAL_DATASETS_API_KEY` - [financialdatasets.ai](https://financialdatasets.ai)
   - `TAVILY_API_KEY` - [tavily.com](https://tavily.com)

3. Copy `.env.example` to `.env` and add your API keys

## Structure

```
FAskills/
├── .claude-plugin/              # Marketplace config
├── .mcp.json                    # MCP server definitions
├── CLAUDE.md                    # Project instructions
└── financial-researcher/        # The plugin
    ├── .claude-plugin/          # Plugin config
    ├── SKILL.md                 # Main skill orchestration
    ├── experts/                 # 7 investor prompts
    ├── processing/              # Python metrics (Piotroski, Altman, Beneish)
    ├── references/              # DRIVER methodology
    ├── reports/                 # Generated analyses
    └── templates/               # Output schemas
```

## Testing

Test the Python processing layer:
```bash
cd financial-researcher
python -m processing.test_pipeline
```

## License

MIT
