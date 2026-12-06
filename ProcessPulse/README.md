# ProcessPulse – Workflow Intelligence Platform

ProcessPulse is a process analytics application built with Python and
Streamlit. It analyzes workflow event logs, identifies unusual case
behaviour, highlights potential bottlenecks, visualizes process flows,
and generates reports.

## Features

### 1. API Integration
- Configurable REST API endpoint
- GET, POST, PUT, PATCH and DELETE requests
- JSON request headers, parameters and payloads
- HTTP response and error handling
- Configurable request timeout

### 2. Process Flow Visualization
- Process flow visualization using Plotly
- Activity nodes and transition edges
- Frequently occurring process paths
- Start and end activity identification

### 3. Bottleneck Detection
- Waiting-time analysis between consecutive activities
- Average, median and maximum waiting times
- Bottleneck scoring
- Relative risk classification

### 4. Advanced Anomaly Detection
- Case-level feature extraction
- Isolation Forest anomaly detection
- Statistical fallback for small datasets
- Normal and anomalous case analysis

### 5. Historical Trend Analysis
- Daily, weekly and monthly aggregation
- Event-volume trend analysis
- Historical process summaries
- Interactive trend charts

### 6. Advanced GenAI Reports
- Gemini API integration
- Executive process summaries
- Bottleneck and anomaly observations
- Actionable recommendations
- Local fallback insights when no API key is configured

### 7. PDF Report Export
- Executive summary
- Activity and transition analysis
- Bottleneck analysis
- Historical trends
- Anomaly results
- GenAI report section

### 8. Dashboard Filters
- Activity filter
- User filter
- Case filter
- Start and end date filters

## Dashboard Pages

1. Executive Dashboard
2. API Intelligence
3. Machine Learning
4. GenAI Insights
5. Process Analytics
6. Data & Reports

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Frontend / Dashboard | Streamlit |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn |
| Anomaly Detection | Isolation Forest |
| Visualization | Plotly |
| API Integration | Requests, REST API |
| Generative AI | Google Gemini API |
| PDF Generation | ReportLab |
| Testing | Pytest |

## Project Structure

```text
ProcessPulse/
│
├── app.py
├── requirements.txt
├── README.md
├── TEST_RESULTS.txt
├── .env.example
├── .gitignore
│
├── .streamlit/
│   └── config.toml
│
├── data/
│   └── sample_event_logs.csv
│
├── src/
│   ├── __init__.py
│   ├── data_loader.py
│   ├── process_mining.py
│   ├── process_visualization.py
│   ├── bottleneck_detection.py
│   ├── anomaly_detection.py
│   ├── trend_analysis.py
│   ├── api_integration.py
│   ├── genai_helper.py
│   └── reporting.py
│
└── tests/
    ├── conftest.py
    └── test_processpulse.py