# Healthcare AI Gap Finder

**An AI-powered tool to identify healthcare access gaps in rural America and recommend where AI interventions could save the most lives.**

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Streamlit](https://img.shields.io/badge/streamlit-1.28+-red.svg)](https://streamlit.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## The Problem

136 hospitals have closed in rural America since 2010. Millions of people live in Health Professional Shortage Areas (HPSAs) with limited access to primary care, dental, and mental health services. When a parent calls at 9 PM because their child has a 103-degree fever, the phone often rings into nothing.

**This tool maps where those gaps are and uses AI to suggest what could be done about them.**

## What It Does

### 1. Healthcare Gap Map
Interactive choropleth visualization of US counties, color-coded by healthcare access gap severity. Built from publicly available CMS and HRSA data.

- Provider shortage areas and severity
- Hospital and facility locations
- Rural vs. urban classification
- Population-to-provider ratios

### 2. County Explorer
Drill into any county to see detailed metrics: what's available, what's missing, and how it compares to state and national averages.

### 3. AI Clinical Advisor (RAG)
Ask natural language questions against clinical guidelines (CDC, USPSTF, CMS). Designed for rural healthcare providers who need quick access to recommendations when specialist consultation isn't available.

**Example questions:**
- "What cancer screenings are recommended for adults over 50?"
- "How should hypertension be managed in patients without access to a specialist?"
- "What are the USPSTF recommendations for diabetes screening?"

## Architecture

```
┌─────────────────────────────────────────────────┐
│                 Streamlit Dashboard              │
│  ┌──────────┐  ┌──────────┐  ┌───────────────┐  │
│  │ Gap Map  │  │ Explorer │  │  AI Advisor   │  │
│  │ (Plotly) │  │ (Charts) │  │ (RAG Chat)    │  │
│  └────┬─────┘  └────┬─────┘  └───────┬───────┘  │
│       │              │                │          │
│  ┌────▼──────────────▼────┐  ┌───────▼───────┐  │
│  │   Processed Data       │  │  LangChain    │  │
│  │   (Parquet files)      │  │  RAG Chain    │  │
│  └────────────────────────┘  └───────┬───────┘  │
│                                      │          │
│                              ┌───────▼───────┐  │
│                              │   ChromaDB    │  │
│                              │  Vector Store │  │
│                              └───────────────┘  │
└─────────────────────────────────────────────────┘
         │
┌────────▼────────────────────────────────────────┐
│              Data Pipeline                       │
│  HRSA API → CMS Data → Census → Transform →     │
│  Gap Score Calculation → Parquet Output          │
└─────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites
- Python 3.9+
- pip

### Installation

```bash
git clone https://github.com/YOUR_USERNAME/healthcare-ai-gap-finder.git
cd healthcare-ai-gap-finder
pip install -r requirements.txt
```

### Run the Dashboard (with demo data)

```bash
streamlit run dashboard/app.py
```

The dashboard works immediately with generated demo data — no setup required.

### Run with Real Data

```bash
# Step 1: Download public datasets
python -m data.scripts.download_data

# Step 2: Transform and calculate gap scores
python -m data.scripts.transform_data

# Step 3: (Optional) Set up RAG for clinical Q&A
# First, download clinical guidelines into rag/guidelines/
# See rag/guidelines/README.md for sources
python -m rag.ingest --guidelines-dir ./rag/guidelines/

# Step 4: Launch
streamlit run dashboard/app.py
```

## Data Sources

All data is publicly available:

| Source | Dataset | URL |
|--------|---------|-----|
| HRSA | Health Professional Shortage Areas | https://data.hrsa.gov |
| CMS | Provider of Services | https://data.cms.gov |
| Census Bureau | Population & Geography | https://data.census.gov |
| USDA | Rural-Urban Continuum Codes | https://www.ers.usda.gov |
| USPSTF | Clinical Recommendations | https://www.uspreventiveservicestaskforce.org |
| CDC | Clinical Practice Guidelines | https://www.cdc.gov |

## Gap Score Methodology

Each county receives a composite gap score (0-100) based on four weighted components:

| Component | Weight | What It Measures |
|-----------|--------|-----------------|
| Provider Shortage | 35% | Provider-to-population ratio vs. national benchmarks |
| Geographic Isolation | 30% | Number and proximity of healthcare facilities |
| Population Vulnerability | 20% | Population size, age demographics, chronic disease prevalence |
| Rural Status | 15% | USDA Rural-Urban Continuum classification |

**Gap Levels:**
- 🟢 **Low** (0-25): Adequate healthcare access
- 🟡 **Medium** (26-50): Some gaps, manageable with telehealth
- 🟠 **High** (51-75): Significant gaps, AI intervention recommended
- 🔴 **Critical** (76-100): Severe shortage, urgent intervention needed

## Project Structure

```
healthcare-ai-gap-finder/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── LICENSE
├── Dockerfile
├── data/
│   ├── raw/                  # Downloaded CSVs (gitignored)
│   ├── processed/            # Transformed parquet files
│   └── scripts/
│       ├── config.py         # Data pipeline configuration
│       ├── download_data.py  # HRSA/CMS/Census data download
│       └── transform_data.py # Cleaning, merging, gap scoring
├── dashboard/
│   ├── app.py                # Streamlit main application
│   ├── pages/
│   │   ├── gap_map.py        # Interactive US county map
│   │   ├── explorer.py       # County drill-down analysis
│   │   └── ai_advisor.py     # RAG-powered clinical Q&A
│   └── components/
│       └── metrics.py        # Reusable metric card widgets
├── rag/
│   ├── config.py             # RAG configuration
│   ├── ingest.py             # Document chunking & embedding
│   ├── vectorstore.py        # ChromaDB vector store
│   ├── chain.py              # LangChain RAG chain
│   └── guidelines/
│       └── README.md         # How to get clinical guidelines
├── notebooks/
│   └── exploration.ipynb     # Data analysis notebook
└── tests/
    └── test_rag.py           # RAG unit tests
```

## Tech Stack

- **Dashboard**: Streamlit, Plotly
- **Data Pipeline**: pandas, NumPy
- **RAG**: LangChain, ChromaDB, sentence-transformers
- **LLM**: OpenAI GPT-4 or Ollama (local, configurable)
- **Storage**: Parquet (data), ChromaDB (vectors)

## Contributing

Contributions welcome! Especially:

- Adding more data sources (state-level health department data, social determinants of health)
- Improving the gap score algorithm with clinical input
- Adding more clinical guidelines to the RAG knowledge base
- Building additional AI intervention prototypes
- Improving visualizations and accessibility

Please open an issue first to discuss what you'd like to change.

## License

MIT License. See [LICENSE](LICENSE) for details.

## Acknowledgments

Built with publicly available data from HRSA, CMS, the Census Bureau, and USDA. Clinical guidelines sourced from USPSTF, CDC, and CMS public documents.

---

*"136 hospitals closed. Millions underserved. AI can help — but only if we know where to look."*

![ai_advisor](https://github.com/user-attachments/assets/eaa53313-e655-4487-bbb5-faf170125768)
![county_explorer](https://github.com/user-attachments/assets/e83079ec-6ba4-4723-874b-25dd78e4f819)
![gap_map](https://github.com/user-attachments/assets/c4d1e102-dccc-49d0-bca9-cb0ab34ef29a)

