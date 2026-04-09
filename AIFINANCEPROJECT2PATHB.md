# Path B: Sentiment Analyzer

## What You Build
A sentiment analysis tool that analyzes news/social media for stocks, allows adjustment of analysis parameters, and shows how sentiment varies across time periods and sources.

## Required App Functionality

1. Accept one or more stock tickers as input
2. Retrieve recent news articles, tweets, or other text data about the stock
3. Analyze sentiment (positive/negative/neutral) using AI or NLP
4. Output sentiment score, trend over time, or buy/sell signal
5. Allow user to adjust time window (e.g., last 7 days, 30 days, 90 days)
6. Allow user to filter or weight by source type (e.g., news only, social only, or weighted blend)
7. Display source article/texts with their individual sentiment scores
8. Show visualization of sentiment over time

## Why Adjustable Inputs Matter
Sentiment changes over time and varies by source. A tool that only shows "current sentiment" without context is not useful. Real analysts need to ask: "Was sentiment better or worse last month?" "Is social media sentiment different from news sentiment?"

## AI-Graded Checklist (60% = 180 points)

### Working Application (40% = 120 points)

| Criterion | Points | Yes/No |
|---|---:|---|
| App runs without crashing | 20 |  |
| Accepts ticker input | 15 |  |
| Retrieves text data (news, tweets, etc.) | 20 |  |
| Produces sentiment score or classification | 15 |  |
| User can adjust time window | 15 |  |
| User can filter or compare by source type | 15 |  |
| Displays individual sources with scores | 10 |  |
| Shows visualization of sentiment over time | 10 |  |

### Required Components (20% = 60 points)

| Criterion | Points | Yes/No |
|---|---:|---|
| Video is 8-12 minutes | 12 |  |
| Video shows app demo with real tickers | 12 |  |
| Webcam view of student visible | 9 |  |
| DRIVER documentation submitted | 12 |  |
| AI usage disclosure included | 8 |  |
| Video transcript provided | 7 |  |

## Instructor-Graded: Explanation Quality (40% = 120 points)

| Question You Must Answer | Excellent (100%) | Adequate (70%) | Insufficient (50%) |
|---|---|---|---|
| "What data source did you use and why?" | Explains source (news API, Twitter, Reddit), why chosen, and potential biases | Names the source without discussing limitations | "I used news data" — no specifics |
| "How does the sentiment analysis work?" | Explains method (LLM prompt, sentiment library, fine-tuned model) and what positive/negative means | States the tool used without explaining logic | Cannot explain how sentiment is determined |
| "How does sentiment change across time windows?" | Demonstrates by adjusting time window, shows how sentiment differs, explains what this means for investment timing | Shows different time windows but doesn't interpret | Cannot demonstrate or explain time window effects |
| "How would you use this in investment decisions?" | Explains how sentiment trend might inform timing, position sizing, or confirmation of fundamental view; acknowledges limitations | States it could help with decisions | Cannot articulate practical application |