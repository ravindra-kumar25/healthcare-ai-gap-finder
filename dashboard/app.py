"""
Healthcare AI Gap Finder - Main Streamlit Application

This application visualizes rural healthcare gaps across the United States
using CMS and HRSA public data. It provides interactive maps, county-level
analysis, and AI-driven recommendations for addressing healthcare access issues.
"""

import streamlit as st
import pandas as pd
import os
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="Healthcare AI Gap Finder",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom styling
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 0.5rem;
    }
    .main-subheader {
        font-size: 1.1rem;
        color: #666666;
        margin-bottom: 2rem;
    }
    .about-section {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin-top: 1rem;
    }
    </style>
    """, unsafe_allow_html=True)


def load_processed_data():
    """
    Load processed data from the data/processed/ directory.
    Returns a dictionary with dataframes or None if files don't exist.
    """
    base_path = Path(__file__).parent.parent / "data" / "processed"

    data = {}

    try:
        if (base_path / "county_gaps.csv").exists():
            data['county_gaps'] = pd.read_csv(base_path / "county_gaps.csv")
        if (base_path / "state_summary.csv").exists():
            data['state_summary'] = pd.read_csv(base_path / "state_summary.csv")
    except Exception as e:
        st.warning(f"Error loading processed data: {e}")

    return data


def initialize_session_state():
    """Initialize session state variables for the application."""
    if 'current_page' not in st.session_state:
        st.session_state.current_page = 'Gap Map'
    if 'selected_state' not in st.session_state:
        st.session_state.selected_state = None
    if 'selected_county' not in st.session_state:
        st.session_state.selected_county = None


def render_sidebar():
    """Render the sidebar with navigation and about section."""
    st.sidebar.markdown("## Navigation")

    # Navigation buttons
    page = st.sidebar.radio(
        "Select Page:",
        ["Gap Map", "County Explorer", "AI Advisor"],
        label_visibility="collapsed"
    )

    st.session_state.current_page = page

    # About section
    st.sidebar.markdown("---")
    st.sidebar.markdown("### About This Project")
    st.sidebar.markdown("""
    **Healthcare AI Gap Finder** uses publicly available CMS and HRSA data to
    identify healthcare access gaps in rural and underserved areas across the
    United States.

    **Key Features:**
    - Interactive county-level gap visualization
    - Detailed drill-down analysis by state and county
    - AI-powered recommendations for bridging healthcare gaps

    **Data Sources:**
    - Centers for Medicare & Medicaid Services (CMS)
    - Health Resources & Services Administration (HRSA)
    - US Census Bureau

    **Metrics Used:**
    - Provider-to-population ratio
    - Distance to nearest healthcare facility
    - Specialty care availability
    - Rural designation status
    """)

    st.sidebar.markdown("---")
    st.sidebar.markdown("*Last Updated: February 2025*")


def main():
    """Main application entry point."""
    initialize_session_state()
    render_sidebar()

    # Header
    st.markdown('<div class="main-header">🏥 Healthcare AI Gap Finder</div>',
                unsafe_allow_html=True)
    st.markdown(
        '<div class="main-subheader">Visualizing Healthcare Access Gaps Across the United States</div>',
        unsafe_allow_html=True
    )

    # Display page content based on navigation
    if st.session_state.current_page == 'Gap Map':
        from pages import gap_map
        gap_map.render()

    elif st.session_state.current_page == 'County Explorer':
        from pages import explorer
        explorer.render()

    elif st.session_state.current_page == 'AI Advisor':
        render_ai_advisor()


def render_ai_advisor():
    """Render the AI Advisor page (placeholder for future expansion)."""
    st.markdown("## AI Healthcare Gap Advisor")
    st.info(
        "The AI Advisor page provides intelligent recommendations for addressing "
        "healthcare gaps in your region of interest. Select 'County Explorer' first "
        "to analyze a specific area, then return here for AI-powered insights."
    )

    st.markdown("### Coming Soon")
    st.markdown("""
    - Personalized gap analysis using machine learning
    - Recommendations for telehealth deployment
    - Diagnostic AI opportunity assessment
    - Resource allocation optimization
    - Impact prediction modeling
    """)


if __name__ == "__main__":
    main()
