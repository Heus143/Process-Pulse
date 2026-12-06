# 🚀 ProcessPulse – Workflow Intelligence Platform

**Transforming Event Logs into Actionable Process Intelligence**

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)
![Machine Learning](https://img.shields.io/badge/Machine%20Learning-Scikit--learn-orange?logo=scikitlearn&logoColor=white)
![GenAI](https://img.shields.io/badge/GenAI-Google%20Gemini-4285F4?logo=googlegemini&logoColor=white)
![Testing](https://img.shields.io/badge/Tests-39%20Passed-success)
![Status](https://img.shields.io/badge/Project-Completed-brightgreen)

---

## 📌 Overview

**ProcessPulse** is an AI-powered Workflow Intelligence Platform designed to analyze business process event logs, identify operational bottlenecks, detect unusual process behavior, and generate actionable insights.

It combines Process Mining, Machine Learning, Generative AI, and interactive visualizations to help users understand workflow performance and support data-driven decision-making.

## ✨ Key Features

### 📊 1. Executive Dashboard
- Monitor total cases, events, activities, and average case duration.
- Track key process performance indicators.
- Apply interactive dashboard filters.

### 🔄 2. Process Flow Visualization
- Visualize business workflows using interactive Sankey diagrams.
- Analyze activity sequences and process transitions.
- Explore different process execution paths.

### 🚧 3. Bottleneck Detection
- Identify transitions with high waiting times.
- Calculate average, median, and maximum transition delays.
- Categorize bottlenecks based on risk levels.

### 🤖 4. Machine Learning Anomaly Detection
- Implement Isolation Forest for anomaly detection.
- Identify unusual case execution patterns.
- Analyze anomaly scores and case-level characteristics.

### 📈 5. Historical Trend Analysis
- Analyze process activity over time.
- Monitor daily event volumes and case trends.
- Identify changes in operational activity.

### 🧠 6. Generative AI Insights
- Integrate Google Gemini API for process intelligence reports.
- Generate quick process insights.
- Create advanced reports covering performance, bottlenecks, trends, and anomalies.
- Provide local fallback insights when the external AI service is unavailable.

### 🔌 7. REST API Integration
- Send HTTP requests to external REST APIs.
- Inspect API responses and parse JSON data.
- Display HTTP status and response information.

### 📄 8. Data & Reports
- Export filtered event data as CSV.
- Generate process analysis reports.
- Export analytical reports as PDF.

---

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Dashboard Framework | Streamlit |
| Data Processing | Pandas, NumPy |
| Data Visualization | Plotly |
| Machine Learning | Scikit-learn, Isolation Forest |
| Generative AI | Google Gemini API |
| API Integration | REST API, Requests |
| PDF Reporting | ReportLab |
| Testing | Pytest |
| Version Control | Git, GitHub |

---

## 🏗️ Project Structure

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
├── tests/
│   ├── conftest.py
│   └── test_processpulse.py
│
└── .streamlit/
    └── config.toml
```

---

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Heus143/Process-Pulse.git
```

### 2. Navigate to the Project Directory

```bash
cd Process-Pulse
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows**

```bash
venv\Scripts\activate
```

**macOS / Linux**

```bash
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Gemini API (Optional)

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Alternatively, configure the API key through Streamlit Secrets when deploying.

**Security Note:** Never commit API keys or confidential credentials to GitHub.

### 6. Run the Application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal to access ProcessPulse.

---

## 🧪 Testing

The project includes automated tests using Pytest.

Run the test suite:

```bash
pytest -v
```

**Latest test result: 39 tests passed.**

---

## 📂 Sample Dataset

The project includes a sample event log dataset for process analysis.

**Dataset Characteristics**

| Metric | Value |
|---|---:|
| Total Cases | 100 |
| Total Events | 724 |
| Unique Activities | 10 |
| Unique Users | 6 |

**Event Log Fields**

| Column | Description |
|---|---|
| `case_id` | Unique process case identifier |
| `activity` | Name of the process activity |
| `timestamp` | Event execution timestamp |
| `user` | User responsible for the activity |

---

## 🔐 Security & Reliability

- API keys are managed through environment variables or deployment secrets.
- Local fallback insights support basic analysis when Gemini is unavailable.
- External API availability and usage limits may affect GenAI functionality.
- Confidential credentials should never be committed to the repository.

---

## 🎯 Project Objectives

- Improve visibility into business process execution.
- Identify workflow inefficiencies and bottlenecks.
- Detect unusual process execution patterns.
- Analyze historical process performance.
- Generate AI-assisted operational insights.
- Support data-driven process improvement.

---

## 👨‍💻 Author

**Hemanth Kumar Divvela**

- 💻 GitHub: [Heus143](https://github.com/Heus143)
- 🚀 Project Repository: [ProcessPulse](https://github.com/Heus143/Process-Pulse)

---

## ⭐ Support

If you find this project useful, consider giving the repository a star!

---

**⚡ ProcessPulse – Turning Process Data into Intelligence.**
