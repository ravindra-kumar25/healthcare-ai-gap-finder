"""
Reusable metric card components for the Healthcare AI Gap Finder dashboard.

Provides styled components for displaying key performance indicators and metrics.
"""

import streamlit as st
import pandas as pd
from typing import Optional, Union


def metric_card(
    label: str,
    value: Union[str, int, float],
    delta: Optional[Union[str, float]] = None,
    delta_color: Optional[str] = None,
    color: Optional[str] = None,
    icon: Optional[str] = None,
    help_text: Optional[str] = None,
) -> None:
    """
    Display a styled metric card in Streamlit.

    Parameters
    ----------
    label : str
        The label/title of the metric
    value : Union[str, int, float]
        The main metric value to display
    delta : Optional[Union[str, float]], optional
        Change value to display (e.g., "+5%" or "-10")
    delta_color : Optional[str], optional
        Color for delta indicator ("normal", "off", "inverse")
    color : Optional[str], optional
        Hex color code for the card accent
    icon : Optional[str], optional
        Emoji or icon to display
    help_text : Optional[str], optional
        Hover help text explaining the metric

    Returns
    -------
    None
    """
    col = st.container()

    with col:
        # Format value
        if isinstance(value, float):
            display_value = f"{value:.1f}"
        else:
            display_value = str(value)

        # Build the metric display
        if icon:
            st.metric(
                label=f"{icon} {label}",
                value=display_value,
                delta=delta,
                delta_color=delta_color,
                help=help_text
            )
        else:
            st.metric(
                label=label,
                value=display_value,
                delta=delta,
                delta_color=delta_color,
                help=help_text
            )


def summary_metrics_row(metrics: list) -> None:
    """
    Display a row of metric cards with equal column spacing.

    Parameters
    ----------
    metrics : list
        List of dictionaries with keys: label, value, delta (optional), icon (optional)

    Returns
    -------
    None

    Example
    -------
    summary_metrics_row([
        {"label": "Total Shortage Areas", "value": 1234, "icon": "📍"},
        {"label": "Population Affected", "value": "2.3M", "icon": "👥"},
        {"label": "Average Gap Score", "value": 68.5, "icon": "📊"},
    ])
    """
    cols = st.columns(len(metrics))

    for idx, (col, metric_data) in enumerate(zip(cols, metrics)):
        with col:
            label = metric_data.get("label", "")
            value = metric_data.get("value", 0)
            delta = metric_data.get("delta")
            icon = metric_data.get("icon")
            help_text = metric_data.get("help")

            metric_card(
                label=label,
                value=value,
                delta=delta,
                icon=icon,
                help_text=help_text
            )


def comparison_metrics(
    metric_name: str,
    county_value: float,
    state_avg: float,
    national_avg: float,
    metric_unit: str = "",
    lower_is_better: bool = False
) -> None:
    """
    Display a metric with comparisons to state and national averages.

    Parameters
    ----------
    metric_name : str
        Name of the metric being displayed
    county_value : float
        The county's value for this metric
    state_avg : float
        The state average value
    national_avg : float
        The national average value
    metric_unit : str, optional
        Unit to display with values (e.g., "per 1000", "%")
    lower_is_better : bool, optional
        If True, lower values are better (for gap metrics). Default is False.

    Returns
    -------
    None
    """
    col1, col2, col3 = st.columns(3)

    def determine_color(val, avg, lower_better):
        """Determine if value is better or worse than average."""
        if lower_better:
            return "off" if val < avg else "normal"
        else:
            return "normal" if val > avg else "off"

    with col1:
        st.metric(
            label=f"County: {metric_name}",
            value=f"{county_value:.2f} {metric_unit}".strip()
        )

    with col2:
        delta_val = county_value - state_avg
        delta_str = f"{delta_val:+.2f}"
        st.metric(
            label=f"State Average: {metric_name}",
            value=f"{state_avg:.2f} {metric_unit}".strip(),
            delta=delta_str,
            delta_color=determine_color(county_value, state_avg, lower_is_better)
        )

    with col3:
        delta_val = county_value - national_avg
        delta_str = f"{delta_val:+.2f}"
        st.metric(
            label=f"National Average: {metric_name}",
            value=f"{national_avg:.2f} {metric_unit}".strip(),
            delta=delta_str,
            delta_color=determine_color(county_value, national_avg, lower_is_better)
        )


def stat_box(
    title: str,
    value: Union[str, int, float],
    description: str = "",
    icon: str = "📊"
) -> None:
    """
    Display a styled statistic box.

    Parameters
    ----------
    title : str
        The title of the statistic
    value : Union[str, int, float]
        The value to display
    description : str, optional
        Additional description text
    icon : str, optional
        Emoji icon to display with the stat

    Returns
    -------
    None
    """
    st.markdown(f"""
    <div style="background-color: #f0f2f6; padding: 1rem; border-radius: 0.5rem;
                border-left: 4px solid #1f77b4; margin-bottom: 1rem;">
        <div style="font-size: 1.2rem; font-weight: bold; margin-bottom: 0.5rem;">
            {icon} {title}
        </div>
        <div style="font-size: 1.8rem; color: #1f77b4; margin-bottom: 0.5rem;">
            {value}
        </div>
        <div style="font-size: 0.9rem; color: #666;">
            {description}
        </div>
    </div>
    """, unsafe_allow_html=True)
