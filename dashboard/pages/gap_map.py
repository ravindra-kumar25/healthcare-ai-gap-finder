"""
Gap Map Visualization Page

This page displays an interactive choropleth map of US counties colored by
healthcare access gap scores, with filters and summary statistics.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from pathlib import Path
from typing import Tuple
import json


def generate_demo_data() -> pd.DataFrame:
    """
    Generate realistic sample data for county healthcare gaps.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: county_fips, county_name, state, state_abbr,
        gap_score, provider_shortage_count, nearest_facility_km, population,
        rural_flag
    """
    # US States data (simplified)
    states = {
        'Alabama': 'AL', 'Alaska': 'AK', 'Arizona': 'AZ', 'Arkansas': 'AR',
        'California': 'CA', 'Colorado': 'CO', 'Connecticut': 'CT', 'Delaware': 'DE',
        'Florida': 'FL', 'Georgia': 'GA', 'Hawaii': 'HI', 'Idaho': 'ID',
        'Illinois': 'IL', 'Indiana': 'IN', 'Iowa': 'IA', 'Kansas': 'KS',
        'Kentucky': 'KY', 'Louisiana': 'LA', 'Maine': 'ME', 'Maryland': 'MD',
        'Massachusetts': 'MA', 'Michigan': 'MI', 'Minnesota': 'MN', 'Mississippi': 'MS',
        'Missouri': 'MO', 'Montana': 'MT', 'Nebraska': 'NE', 'Nevada': 'NV',
        'New Hampshire': 'NH', 'New Jersey': 'NJ', 'New Mexico': 'NM', 'New York': 'NY',
        'North Carolina': 'NC', 'North Dakota': 'ND', 'Ohio': 'OH', 'Oklahoma': 'OK',
        'Oregon': 'OR', 'Pennsylvania': 'PA', 'Rhode Island': 'RI', 'South Carolina': 'SC',
        'South Dakota': 'SD', 'Tennessee': 'TN', 'Texas': 'TX', 'Utah': 'UT',
        'Vermont': 'VT', 'Virginia': 'VA', 'Washington': 'WA', 'West Virginia': 'WV',
        'Wisconsin': 'WI', 'Wyoming': 'WY'
    }

    # Generate county data
    np.random.seed(42)
    counties_per_state = 8

    data = []
    county_id = 1000

    for state_name, state_abbr in states.items():
        for i in range(counties_per_state):
            county_id += 1

            # Generate somewhat realistic gap scores with regional variation
            if state_abbr in ['MS', 'LA', 'WV', 'KY', 'AR', 'NM', 'OK', 'MT']:
                # Higher gaps in historically underserved states
                base_gap = np.random.normal(72, 12)
            elif state_abbr in ['MA', 'CT', 'NJ', 'NY', 'CA', 'IL']:
                # Lower gaps in densely populated states
                base_gap = np.random.normal(35, 15)
            else:
                # Medium gaps in other states
                base_gap = np.random.normal(55, 18)

            gap_score = np.clip(base_gap, 0, 100)
            rural_flag = gap_score > 60

            data.append({
                'county_fips': county_id,
                'county_name': f"{state_name} County {i+1}",
                'state': state_name,
                'state_abbr': state_abbr,
                'gap_score': gap_score,
                'provider_shortage_count': int(np.random.normal(
                    8 if rural_flag else 2, 3)),
                'nearest_facility_km': np.random.normal(
                    45 if rural_flag else 8, 25) if rural_flag else np.random.normal(5, 3),
                'population': int(np.random.lognormal(
                    10.5 if not rural_flag else 9.8, 1.2)),
                'rural_flag': rural_flag
            })

    df = pd.DataFrame(data)
    df['nearest_facility_km'] = df['nearest_facility_km'].clip(lower=0)
    df['provider_shortage_count'] = df['provider_shortage_count'].clip(lower=0)
    return df


def load_gap_data() -> pd.DataFrame:
    """
    Load gap data from processed files or generate demo data.

    Returns
    -------
    pd.DataFrame
        County gap data
    """
    base_path = Path(__file__).parent.parent.parent / "data" / "processed"

    if (base_path / "county_gaps.csv").exists():
        try:
            return pd.read_csv(base_path / "county_gaps.csv")
        except Exception as e:
            st.warning(f"Error loading county_gaps.csv: {e}. Using demo data.")

    return generate_demo_data()


def create_choropleth_map(df: pd.DataFrame, selected_states: list = None,
                          gap_range: Tuple[float, float] = (0, 100),
                          rural_only: bool = False) -> go.Figure:
    """
    Create an interactive choropleth map of county healthcare gaps.

    Parameters
    ----------
    df : pd.DataFrame
        County gap data with columns: county_name, state, state_abbr, gap_score,
        provider_shortage_count, nearest_facility_km, population
    selected_states : list, optional
        List of state abbreviations to display. If None, show all states.
    gap_range : Tuple[float, float], optional
        Tuple of (min_gap, max_gap) for filtering
    rural_only : bool, optional
        If True, show only rural counties

    Returns
    -------
    go.Figure
        Plotly figure object with choropleth map
    """
    filtered_df = df.copy()

    # Apply filters
    if selected_states:
        filtered_df = filtered_df[filtered_df['state_abbr'].isin(selected_states)]

    filtered_df = filtered_df[
        (filtered_df['gap_score'] >= gap_range[0]) &
        (filtered_df['gap_score'] <= gap_range[1])
    ]

    if rural_only:
        filtered_df = filtered_df[filtered_df['rural_flag']]

    # Create hover text
    filtered_df['hover_text'] = filtered_df.apply(
        lambda row: (
            f"<b>{row['county_name']}, {row['state_abbr']}</b><br>"
            f"Gap Score: {row['gap_score']:.1f}<br>"
            f"Provider Shortages: {row['provider_shortage_count']}<br>"
            f"Nearest Facility: {row['nearest_facility_km']:.1f} km<br>"
            f"Population: {row['population']:,}<br>"
            f"Rural: {'Yes' if row['rural_flag'] else 'No'}"
        ),
        axis=1
    )

    # Create choropleth using county FIPS codes
    fig = px.choropleth_mapbox(
        filtered_df,
        locations='county_fips',
        color='gap_score',
        hover_name='county_name',
        hover_data={
            'county_fips': False,
            'gap_score': ':.1f',
            'provider_shortage_count': True,
            'nearest_facility_km': ':.1f',
            'population': ':,',
            'rural_flag': False,
            'hover_text': False
        },
        customdata=filtered_df[['county_name', 'state_abbr', 'gap_score',
                                'provider_shortage_count', 'nearest_facility_km',
                                'population', 'rural_flag']],
        color_continuous_scale=px.colors.sequential.RdYlGn_r,
        range_color=(0, 100),
        mapbox_style="open-street-map",
        zoom=3,
        center={"lat": 37.0902, "lon": -95.7129},
        labels={'gap_score': 'Gap Score'}
    )

    # Customize hover template
    fig.update_traces(
        hovertemplate=(
            "<b>%{customdata[0]}, %{customdata[1]}</b><br>" +
            "Gap Score: %{customdata[2]:.1f}<br>" +
            "Provider Shortages: %{customdata[3]}<br>" +
            "Nearest Facility: %{customdata[4]:.1f} km<br>" +
            "Population: %{customdata[5]:,}<br>" +
            "Rural: %{customdata[6]}<br>" +
            "<extra></extra>"
        )
    )

    fig.update_layout(
        title="US County Healthcare Access Gaps",
        height=600,
        margin={"r": 0, "t": 50, "l": 0, "b": 0},
        font=dict(size=12),
    )

    return fig


def render() -> None:
    """Render the Gap Map page."""
    st.markdown("## Healthcare Access Gap Map")
    st.markdown(
        "Interactive visualization of healthcare access gaps across US counties. "
        "Green indicates good access, red indicates severe gaps."
    )

    # Load data
    df = load_gap_data()

    # Summary statistics
    st.markdown("### Key Metrics")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label="Total Counties Analyzed",
            value=len(df),
            help="Number of US counties in the dataset"
        )

    with col2:
        total_pop = df['population'].sum()
        st.metric(
            label="Population Affected",
            value=f"{total_pop/1e6:.1f}M",
            help="Total population in analyzed counties"
        )

    with col3:
        avg_gap = df['gap_score'].mean()
        st.metric(
            label="Average Gap Score",
            value=f"{avg_gap:.1f}",
            help="0 = good access, 100 = severe gaps"
        )

    with col4:
        severe_count = len(df[df['gap_score'] > 75])
        st.metric(
            label="Severe Gap Areas",
            value=severe_count,
            help="Counties with gap score > 75"
        )

    st.markdown("---")

    # Filters
    st.markdown("### Filters")
    filter_col1, filter_col2, filter_col3 = st.columns(3)

    with filter_col1:
        all_states = sorted(df['state_abbr'].unique())
        selected_states = st.multiselect(
            "States:",
            all_states,
            default=all_states[:5],
            help="Select states to display on the map"
        )

    with filter_col2:
        gap_range = st.slider(
            "Gap Score Range:",
            min_value=0.0,
            max_value=100.0,
            value=(0.0, 100.0),
            step=5.0,
            help="Filter by healthcare access gap score (0=good, 100=severe)"
        )

    with filter_col3:
        rural_only = st.checkbox(
            "Rural Areas Only",
            value=False,
            help="Show only rural counties"
        )

    st.markdown("---")

    # Create and display map
    if selected_states:
        fig = create_choropleth_map(
            df,
            selected_states=selected_states if selected_states else None,
            gap_range=gap_range,
            rural_only=rural_only
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("Please select at least one state to display.")

    # Data table
    st.markdown("### County Details")
    filtered_df = df.copy()

    if selected_states:
        filtered_df = filtered_df[filtered_df['state_abbr'].isin(selected_states)]

    filtered_df = filtered_df[
        (filtered_df['gap_score'] >= gap_range[0]) &
        (filtered_df['gap_score'] <= gap_range[1])
    ]

    if rural_only:
        filtered_df = filtered_df[filtered_df['rural_flag']]

    # Sort by gap score descending
    filtered_df = filtered_df.sort_values('gap_score', ascending=False)

    # Display top counties with gaps
    st.dataframe(
        filtered_df[[
            'county_name', 'state_abbr', 'gap_score', 'provider_shortage_count',
            'nearest_facility_km', 'population', 'rural_flag'
        ]].rename(columns={
            'county_name': 'County',
            'state_abbr': 'State',
            'gap_score': 'Gap Score',
            'provider_shortage_count': 'Shortages',
            'nearest_facility_km': 'Dist. to Facility (km)',
            'population': 'Population',
            'rural_flag': 'Rural'
        }),
        use_container_width=True,
        hide_index=True,
    )
