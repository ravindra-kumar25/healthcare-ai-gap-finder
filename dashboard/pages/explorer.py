"""
County Explorer Page

Provides detailed drill-down analysis of healthcare metrics for selected
counties with comparisons to state and national averages.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from pathlib import Path


def generate_demo_data() -> pd.DataFrame:
    """
    Generate realistic sample county healthcare data.

    Returns
    -------
    pd.DataFrame
        DataFrame with detailed county metrics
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

            # Generate gap scores
            if state_abbr in ['MS', 'LA', 'WV', 'KY', 'AR', 'NM', 'OK', 'MT']:
                base_gap = np.random.normal(72, 12)
            elif state_abbr in ['MA', 'CT', 'NJ', 'NY', 'CA', 'IL']:
                base_gap = np.random.normal(35, 15)
            else:
                base_gap = np.random.normal(55, 18)

            gap_score = np.clip(base_gap, 0, 100)
            rural_flag = gap_score > 60
            population = int(np.random.lognormal(10.5 if not rural_flag else 9.8, 1.2))

            # Provider-to-population ratio (per 1000 people)
            provider_ratio = np.random.normal(2.5 if not rural_flag else 0.8, 0.8)
            provider_ratio = max(0.1, provider_ratio)

            # Facility types (0 = not present, 1 = present)
            facilities = {
                'has_hospital': int(np.random.uniform() > (0.3 if rural_flag else 0.05)),
                'has_urgent_care': int(np.random.uniform() > (0.6 if rural_flag else 0.1)),
                'has_specialist': int(np.random.uniform() > (0.7 if rural_flag else 0.15)),
                'has_mental_health': int(np.random.uniform() > (0.8 if rural_flag else 0.2)),
                'has_dental': int(np.random.uniform() > (0.6 if rural_flag else 0.1))
            }

            data.append({
                'county_fips': county_id,
                'county_name': f"{state_name} County {i+1}",
                'state': state_name,
                'state_abbr': state_abbr,
                'gap_score': gap_score,
                'provider_ratio': provider_ratio,
                'nearest_hospital_km': np.random.normal(45 if rural_flag else 8, 25),
                'population': population,
                'rural_flag': rural_flag,
                **facilities
            })

    df = pd.DataFrame(data)
    df['nearest_hospital_km'] = df['nearest_hospital_km'].clip(lower=1)
    return df


def load_explorer_data() -> pd.DataFrame:
    """Load explorer data from processed files or generate demo data."""
    base_path = Path(__file__).parent.parent.parent / "data" / "processed"

    if (base_path / "county_gaps.csv").exists():
        try:
            return pd.read_csv(base_path / "county_gaps.csv")
        except Exception as e:
            st.warning(f"Error loading county data: {e}. Using demo data.")

    return generate_demo_data()


def get_ai_recommendations(county_data: dict) -> list:
    """
    Generate AI opportunity recommendations based on county gaps.

    Parameters
    ----------
    county_data : dict
        Dictionary with county metrics

    Returns
    -------
    list
        List of AI opportunity recommendations
    """
    recommendations = []
    gap_score = county_data.get('gap_score', 0)
    facilities = {
        'hospital': county_data.get('has_hospital', 0),
        'urgent_care': county_data.get('has_urgent_care', 0),
        'specialist': county_data.get('has_specialist', 0),
        'mental_health': county_data.get('has_mental_health', 0),
        'dental': county_data.get('has_dental', 0)
    }

    # Telehealth recommendation
    if gap_score > 60:
        recommendations.append({
            'title': 'Telehealth Expansion',
            'description': 'Deploy remote consultation platforms for primary care and specialist consultations',
            'potential_impact': 'High',
            'implementation_effort': 'Medium'
        })

    # AI diagnostic tools
    if facilities['specialist'] == 0:
        recommendations.append({
            'title': 'AI Diagnostic Support',
            'description': 'Implement AI-powered diagnostic tools to assist limited specialist availability',
            'potential_impact': 'High',
            'implementation_effort': 'Medium'
        })

    # Mental health monitoring
    if facilities['mental_health'] == 0:
        recommendations.append({
            'title': 'Digital Mental Health Monitoring',
            'description': 'Deploy AI chatbots and monitoring systems for mental health support and crisis detection',
            'potential_impact': 'Medium',
            'implementation_effort': 'Low'
        })

    # Chronic disease management
    if gap_score > 50:
        recommendations.append({
            'title': 'Chronic Disease AI Monitoring',
            'description': 'Use wearables and AI to monitor chronic conditions and prevent complications',
            'potential_impact': 'Medium',
            'implementation_effort': 'Medium'
        })

    # Dental care solutions
    if facilities['dental'] == 0:
        recommendations.append({
            'title': 'AI-Powered Dental Screening',
            'description': 'Deploy computer vision for preliminary dental assessment and triage',
            'potential_impact': 'Low',
            'implementation_effort': 'Low'
        })

    # Provider shortage mitigation
    if gap_score > 70:
        recommendations.append({
            'title': 'Provider Shortage Mitigation',
            'description': 'Use AI scheduling and referral systems to optimize limited provider capacity',
            'potential_impact': 'High',
            'implementation_effort': 'Medium'
        })

    return recommendations


def render() -> None:
    """Render the County Explorer page."""
    st.markdown("## County Explorer")
    st.markdown(
        "Explore detailed healthcare metrics for specific counties and receive "
        "AI-powered recommendations."
    )

    # Load data
    df = load_explorer_data()

    # State and County selection
    col1, col2 = st.columns(2)

    with col1:
        selected_state = st.selectbox(
            "Select State:",
            sorted(df['state'].unique()),
            key='explorer_state'
        )

    # Filter counties by selected state
    state_counties = sorted(df[df['state'] == selected_state]['county_name'].unique())

    with col2:
        selected_county = st.selectbox(
            "Select County:",
            state_counties,
            key='explorer_county'
        )

    st.markdown("---")

    # Get selected county data
    county_df = df[(df['state'] == selected_state) &
                   (df['county_name'] == selected_county)]

    if county_df.empty:
        st.error("County data not found.")
        return

    county_data = county_df.iloc[0].to_dict()

    # Calculate state and national averages
    state_df = df[df['state'] == selected_state]
    national_df = df

    # Detailed metrics section
    st.markdown(f"### {selected_county}, {selected_state}")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            label="Gap Score",
            value=f"{county_data['gap_score']:.1f}",
            delta=f"{county_data['gap_score'] - state_df['gap_score'].mean():.1f}",
            delta_color="inverse",
            help="0 = good access, 100 = severe gaps"
        )

    with col2:
        st.metric(
            label="Population",
            value=f"{county_data['population']:,}",
            help="Total county population"
        )

    with col3:
        rural_status = "Rural" if county_data['rural_flag'] else "Urban"
        st.metric(
            label="Area Type",
            value=rural_status,
            help="Classification as rural or urban area"
        )

    st.markdown("---")

    # Healthcare Infrastructure
    st.markdown("### Healthcare Infrastructure")

    # Create facility availability comparison
    facility_types = ['Hospital', 'Urgent Care', 'Specialist', 'Mental Health', 'Dental']
    county_facilities = [
        county_data.get('has_hospital', 0),
        county_data.get('has_urgent_care', 0),
        county_data.get('has_specialist', 0),
        county_data.get('has_mental_health', 0),
        county_data.get('has_dental', 0)
    ]

    state_avg_facilities = [
        state_df.get(f'has_{["hospital", "urgent_care", "specialist", "mental_health", "dental"][i]}', 0).mean()
        for i in range(5)
    ]

    national_avg_facilities = [
        national_df.get(f'has_{["hospital", "urgent_care", "specialist", "mental_health", "dental"][i]}', 0).mean()
        for i in range(5)
    ]

    fig_facilities = go.Figure(data=[
        go.Bar(name='Selected County', x=facility_types, y=county_facilities),
        go.Bar(name='State Average', x=facility_types, y=state_avg_facilities),
        go.Bar(name='National Average', x=facility_types, y=national_avg_facilities),
    ])

    fig_facilities.update_layout(
        title="Healthcare Facility Types",
        barmode='group',
        height=400,
        xaxis_title="Facility Type",
        yaxis_title="Available (1 = Yes, 0 = No)",
        hovermode='x unified'
    )

    st.plotly_chart(fig_facilities, use_container_width=True)

    # Provider metrics
    st.markdown("### Provider Metrics")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            label="Provider-to-Population Ratio",
            value=f"{county_data['provider_ratio']:.2f}",
            delta=f"{county_data['provider_ratio'] - state_df['provider_ratio'].mean():.2f}",
            help="Providers per 1000 people"
        )

    with col2:
        st.metric(
            label="Nearest Hospital (km)",
            value=f"{county_data['nearest_hospital_km']:.1f}",
            delta=f"{county_data['nearest_hospital_km'] - state_df['nearest_hospital_km'].mean():.1f}",
            delta_color="off",
            help="Distance to nearest hospital"
        )

    with col3:
        st.metric(
            label="Specialty Care Gap",
            value=f"{(1 - county_data.get('has_specialist', 0)) * 100:.0f}%",
            help="Percentage gap in specialty care availability"
        )

    st.markdown("---")

    # Comparison chart
    st.markdown("### Gap Score Comparison")

    comparison_data = pd.DataFrame({
        'Category': ['County', 'State Avg', 'National Avg'],
        'Gap Score': [
            county_data['gap_score'],
            state_df['gap_score'].mean(),
            national_df['gap_score'].mean()
        ]
    })

    fig_comparison = px.bar(
        comparison_data,
        x='Category',
        y='Gap Score',
        color='Gap Score',
        color_continuous_scale='RdYlGn_r',
        range_color=(0, 100),
        height=400,
        title="Healthcare Gap Score Comparison"
    )

    st.plotly_chart(fig_comparison, use_container_width=True)

    st.markdown("---")

    # AI Opportunity Areas
    st.markdown("### AI Opportunity Areas")
    st.markdown(
        "Recommendations for AI-powered solutions to address healthcare gaps in this county:"
    )

    recommendations = get_ai_recommendations(county_data)

    if recommendations:
        for i, rec in enumerate(recommendations, 1):
            with st.expander(f"🤖 {rec['title']}", expanded=(i == 1)):
                st.markdown(f"**Description:** {rec['description']}")
                col1, col2 = st.columns(2)
                with col1:
                    impact_color = {
                        'High': '🟢',
                        'Medium': '🟡',
                        'Low': '🟠'
                    }.get(rec['potential_impact'], '⚪')
                    st.markdown(f"**Potential Impact:** {impact_color} {rec['potential_impact']}")
                with col2:
                    effort_color = {
                        'Low': '🟢',
                        'Medium': '🟡',
                        'High': '🔴'
                    }.get(rec['implementation_effort'], '⚪')
                    st.markdown(
                        f"**Implementation Effort:** {effort_color} {rec['implementation_effort']}"
                    )
    else:
        st.info("No major AI opportunity areas identified for this county at this time.")

    st.markdown("---")

    # Data export section
    st.markdown("### Export County Data")
    col1, col2 = st.columns(2)

    with col1:
        if st.button("📥 Download County Details (CSV)"):
            csv = county_df.to_csv(index=False)
            st.download_button(
                label="Download CSV",
                data=csv,
                file_name=f"{selected_county.replace(' ', '_')}_{selected_state}_details.csv",
                mime="text/csv"
            )

    with col2:
        st.info(f"County FIPS Code: {int(county_data['county_fips'])}")
