Path A: Portfolio Optimizer

#################

Required App Functionality:

1. Accept 5-15 stock tickers as input
2. Retrieve historical price data
3. Calculate expected returns and risk (volatility/covariance)
4. Optimize using a defined objective (e.g., max Sharpe, min variance, target return)
5. Output: Optimal weights for each stock, expected portfolio return, expected portfolio risk
6. Allow user to adjust constraints (e.g., max weight per stock, target return level)
7. Allow user to adjust risk preference (e.g., risk tolerance slider, or compare max Sharpe vs. min
variance)
8. Display efficient frontier showing risk-return tradeoff

Why Adjustable Inputs Matter

Different investors have different constraints and risk tolerances. A
tool that only produces one "optimal" portfolio is not useful. Real portfolio managers need to ask:
"What if I limit each stock to 20% max?" "What if the client wants lower risk?

########################################################

AI-Graded Checklist (60% = 180 points)

Working Application (40% = 120 points)

-App runs without crashing 20
-Accepts multiple tickers (5+) 15
-Retrieves historical price data 15
-Calculates and displays optimal weights 15
-Shows expected portfolio return and risk 15
-User can adjust at least one constraint (max weight, target return, etc.) 15
-User can compare different objectives or risk levels 10
-Displays efficient frontier or risk-return visualization 15

Required Components (20% = 60 points)

-Video is 8-12 minutes 12
-Video shows app demo with real tickers 12
-Webcam view of student visible 9
-DRIVER documentation submitted 12
-AI usage disclosure included 8
-Video transcript provided 7

#########################################################

Instructor-Graded: Explanation Quality (40% = 120 points)

# Instructor-Graded: Explanation Quality (40% = 120 points)

| Question You Must Answer | Excellent (100%) | Adequate (70%) | Insufficient (50%) |
|---|---|---|---|
| "What optimization objective did you use and why?" | Explains max Sharpe, min variance, or target return; justifies choice for the use case | States the objective without explaining why | "It optimizes the portfolio" — no specifics |
| "How did you estimate expected returns?" | Explains method (historical average, CAPM, etc.) and acknowledges limitations | States method without discussing limitations | Cannot explain how returns are estimated |
| "How do constraints affect the optimal portfolio?" | Demonstrates by adjusting a constraint, shows how weights change, explains the tradeoff | Shows constraint adjustment but doesn't explain impact | Cannot demonstrate or explain constraint effects |
| "What does the efficient frontier show?" | Explains risk-return tradeoff, points out where different portfolios sit, explains what an investor would choose based on risk tolerance | Points to chart, identifies optimal point | Cannot explain the visualization |
|