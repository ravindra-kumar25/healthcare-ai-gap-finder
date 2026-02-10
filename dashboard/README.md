# Healthcare AI Gap Finder Dashboard

A professional Streamlit dashboard for visualizing and analyzing rural healthcare gaps across the United States using CMS and HRSA public data.

## Features

### 🗺️ Gap Map
- Interactive choropleth map of US counties colored by healthcare access gap scores
- Filters: state selection, gap severity slider, rural-only toggle
- Summary statistics cards showing total shortage areas, affected population, and average gap scores
- Hover tooltips with detailed county information
- Color scale from green (good access) to red (severe gaps)

### 🔍 County Explorer
- Drill-down analysis for individual counties
- Detailed metrics comparison: county vs state average vs national average
- Healthcare infrastructure assessment (hospitals, urgent care, specialists, mental health, dental)
- Provider-to-population ratios
- Distance to nearest facility

### 🤖 AI Advisor (Coming Soon)
- AI-powered recommendations for addressing healthcare gaps
- Telehealth deployment suggestions
- Diagnostic AI opportunity assessment
- Chronic disease monitoring recommendations
- Resource allocation optimization

## Installation

### Prerequisites
- Python 3.8+
- pip

### Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the dashboard:
```bash
streamlit run app.py
```

The dashboard will open in your default browser at `http://localhost:8501`

## Project Structure

```
dashboard/
├── app.py                      # Main Streamlit application
├── requirements.txt            # Python dependencies
├── components/
│   ├── __init__.py
│   └── metrics.py             # Reusable metric card components
└── pages/
    ├── __init__.py
    ├── gap_map.py             # Gap visualization page
    └── explorer.py            # County drill-down page
```

## Data Sources

The dashboard uses data from:
- **Centers for Medicare & Medicaid Services (CMS)**: Healthcare provider information
- **Health Resources & Services Administration (HRSA)**: Healthcare shortage areas
- **US Census Bureau**: Population and demographic data

## Demo Mode

The dashboard includes built-in demo data generation, so it works immediately without requiring actual data files. Generated sample data includes:

- 50 US states with 8 counties each (400+ counties)
- Realistic healthcare gap scores based on regional factors
- Provider shortage counts and facility distances
- Population distribution
- Rural/urban classification

To use your own processed data, place CSV files in:
```
../data/processed/
├── county_gaps.csv            # Main county gap data
└── state_summary.csv          # State-level summaries
```

## Configuration

### Streamlit Configuration
The app uses wide layout for better visibility of maps and charts. Customize in `app.py`:

```python
st.set_page_config(
    page_title="Healthcare AI Gap Finder",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)
```

### Color Scales
- Gap maps use RdYlGn_r (Red-Yellow-Green reversed) color scale
- Red indicates severe healthcare gaps
- Green indicates good healthcare access

## Gap Score Interpretation

- **0-25**: Excellent healthcare access
- **26-50**: Good healthcare access with some gaps
- **51-75**: Significant healthcare access gaps
- **76-100**: Severe healthcare access gaps

## AI Opportunity Areas

The County Explorer provides recommendations based on identified gaps:

1. **Telehealth Expansion** - Remote consultations for underserved areas
2. **AI Diagnostic Support** - AI tools to support limited specialist availability
3. **Digital Mental Health** - AI chatbots and crisis detection systems
4. **Chronic Disease Monitoring** - AI-powered wearable integration
5. **Provider Shortage Mitigation** - AI scheduling and referral optimization

## Technologies Used

- **Streamlit**: Web framework for data applications
- **Plotly**: Interactive visualization and mapping
- **Pandas**: Data manipulation and analysis
- **NumPy**: Numerical computations

## Future Enhancements

- Integration with real CMS/HRSA APIs
- Time-series analysis of healthcare gaps
- Predictive modeling for future gaps
- ML-based AI recommendation engine
- Advanced demographic analysis
- Export to various formats (PDF, Excel)
- Multi-language support

## License

This project uses publicly available government data from CMS and HRSA.

## Contact

For questions or suggestions about the Healthcare AI Gap Finder, please reach out to the project maintainers.
