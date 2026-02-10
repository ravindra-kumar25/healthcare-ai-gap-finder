# Quick Start Guide

## Run the Dashboard in 3 Steps

### 1. Install Dependencies
```bash
cd dashboard
pip install -r requirements.txt
```

### 2. Run Streamlit
```bash
streamlit run app.py
```

### 3. Open in Browser
The dashboard will automatically open at `http://localhost:8501`

## What You'll See

### Gap Map Page
- Interactive choropleth map of US counties colored by healthcare gaps
- Real-time filters for states, gap severity, and rural areas
- Detailed data table with sortable columns
- Summary statistics cards

### County Explorer Page
- Select any state and county for detailed analysis
- See facility types, provider ratios, and distance metrics
- Compare county metrics to state and national averages
- Get AI-powered recommendations for addressing gaps

### Navigation
Use the sidebar to switch between pages. The sidebar also contains project information and about section.

## Demo Data

All pages include automatic demo data generation, so the dashboard is fully functional out of the box:

- **400+ counties** with realistic healthcare gap data
- **5 facility types** tracked (hospital, urgent care, specialist, mental health, dental)
- **Regional variation** in gap scores (higher in rural/southern states)
- **AI recommendations** based on identified gaps

## Using Real Data

To use your own processed data:

1. Create directory structure:
```
healthcare-ai-gap-finder/
├── data/
│   └── processed/
│       ├── county_gaps.csv
│       └── state_summary.csv
└── dashboard/
```

2. Place your CSV files in `data/processed/`

3. The app will automatically load your data instead of generating demos

## Expected CSV Format

### county_gaps.csv
```
county_fips,county_name,state,state_abbr,gap_score,provider_shortage_count,nearest_facility_km,population,rural_flag
```

### state_summary.csv
```
state,state_abbr,avg_gap_score,total_population,num_counties
```

## Troubleshooting

**"streamlit: command not found"**
- Run: `pip install streamlit`
- Make sure you're in a Python environment with requirements installed

**Map not displaying**
- Check internet connection (Plotly needs to download map tiles)
- Try refreshing the browser

**Demo data generation errors**
- Clear cache: Delete `.streamlit/` hidden folder
- Reinstall Streamlit: `pip install --upgrade streamlit`

## System Requirements

- Python 3.8 or higher
- 200MB disk space
- 500MB RAM minimum (1GB+ recommended)
- Internet connection (for interactive map rendering)

## Development Mode

For development, enable Streamlit's debug mode:
```bash
streamlit run app.py --logger.level=debug
```

## Performance Tips

1. **Reduce data size** - Filter to fewer states initially
2. **Use state filters** - Only display relevant states on the map
3. **Cache data** - Use `@st.cache_data` for large datasets
4. **Optimize charts** - Plotly charts render faster than matplotlib

## Next Steps

1. Replace demo data with real CMS/HRSA data
2. Add more visualizations (trend analysis, predictions)
3. Implement export functionality (PDF reports)
4. Connect to backend API for real-time updates
5. Add user authentication for sensitive data

Enjoy exploring healthcare gaps!
