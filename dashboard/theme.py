"""Visual styling and Plotly theme for GSR Intelligence."""

import streamlit as st

PALETTE = {
    "navy": "#0F1E36",
    "slate": "#334155",
    "muted": "#64748B",
    "border": "#E2E8F0",
    "surface": "#FFFFFF",
    "bg": "#F8FAFC",
    "accent": "#0E7490",       # Deep teal
    "accent_light": "#E0F2FE",
    "amber": "#B45309",        # Shock / alert amber
    "coral": "#BE123C",        # High risk / worse error
    "emerald": "#047857",      # Better error / exporter balance
    "indigo": "#4338CA",
    "series": [
        "#0F1E36",
        "#0E7490",
        "#B45309",
        "#BE123C",
        "#047857",
        "#4338CA",
    ],
}

MODEL_COLORS = {
    "Baseline": "#0F1E36",
    "Exposure_Aware": "#0E7490",
    "Synchronisation_Aware": "#B45309",
    "Family_Aware": "#BE123C",
    "Ext_Volatility_Aware": "#4338CA",
    "Ext_Persistence_Aware": "#7C3AED",
    "Ext_Cooccurrence_4Bucket": "#047857",
}


def apply_app_theme() -> None:
    """Inject refined institutional research CSS into Streamlit."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }
        .stApp {
            background-color: #F8FAFC;
        }
        section[data-testid="stSidebar"] {
            background-color: #0F1E36;
            border-right: 1px solid #1E293B;
        }
        section[data-testid="stSidebar"] * {
            color: #E2E8F0 !important;
        }
        section[data-testid="stSidebar"] .stRadio label {
            padding: 0.35rem 0.6rem;
            border-radius: 6px;
            transition: background 0.15s ease;
        }
        section[data-testid="stSidebar"] .stRadio label:hover {
            background: rgba(255, 255, 255, 0.08);
        }
        /* Ensure all selectboxes, inputs, and dropdown popovers stay high-contrast */
        div[data-baseweb="select"] > div,
        div[data-baseweb="input"] > div,
        div[data-baseweb="base-input"] {
            background-color: #FFFFFF !important;
            color: #0F1E36 !important;
            border-color: #CBD5E1 !important;
        }
        div[data-baseweb="select"] span,
        div[data-baseweb="select"] input,
        div[data-baseweb="popover"] li,
        ul[role="listbox"] li {
            color: #0F1E36 !important;
        }
        div[data-baseweb="popover"] > div,
        ul[role="listbox"] {
            background-color: #FFFFFF !important;
        }
        ul[role="listbox"] li:hover {
            background-color: #F1F5F9 !important;
        }
        .gsr-hero {
            background: linear-gradient(125deg, #0F1E36 0%, #163A5F 60%, #0E7490 100%);
            color: #FFFFFF;
            padding: 1.5rem 1.8rem;
            border-radius: 12px;
            margin-bottom: 1.25rem;
            box-shadow: 0 4px 16px rgba(15, 30, 54, 0.12);
        }
        .gsr-hero h1 {
            margin: 0 0 0.35rem 0;
            font-size: 1.75rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: #FFFFFF;
        }
        .gsr-hero p {
            margin: 0;
            color: #CBD5E1;
            font-size: 0.94rem;
            line-height: 1.45;
        }
        .gsr-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 1rem 1.15rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
            height: 100%;
        }
        .gsr-card-label {
            font-size: 0.74rem;
            font-weight: 600;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            color: #64748B;
            margin-bottom: 0.25rem;
        }
        .gsr-card-value {
            font-size: 1.45rem;
            font-weight: 700;
            color: #0F1E36;
            line-height: 1.2;
        }
        .gsr-card-sub {
            font-size: 0.78rem;
            color: #475569;
            margin-top: 0.25rem;
        }
        .gsr-callout {
            background: #F0F9FF;
            border-left: 4px solid #0E7490;
            padding: 0.85rem 1.1rem;
            border-radius: 0 8px 8px 0;
            color: #0F1E36;
            font-size: 0.88rem;
            margin: 0.8rem 0 1rem 0;
        }
        .gsr-warning {
            background: #FFFBEB;
            border-left: 4px solid #B45309;
            padding: 0.85rem 1.1rem;
            border-radius: 0 8px 8px 0;
            color: #78350F;
            font-size: 0.88rem;
            margin: 0.8rem 0 1rem 0;
        }
        .gsr-section-title {
            font-size: 1.08rem;
            font-weight: 650;
            color: #0F1E36;
            margin: 1.15rem 0 0.5rem 0;
            padding-bottom: 0.3rem;
            border-bottom: 1px solid #E2E8F0;
        }
        .badge-orig {
            display: inline-block;
            background: #0F1E36;
            color: #FFFFFF;
            font-size: 0.75rem;
            font-weight: 600;
            padding: 0.12rem 0.45rem;
            border-radius: 4px;
        }
        .badge-new {
            display: inline-block;
            background: #0E7490;
            color: #FFFFFF;
            font-size: 0.75rem;
            font-weight: 600;
            padding: 0.12rem 0.45rem;
            border-radius: 4px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, sub: str = "") -> None:
    """Render a compact institutional KPI metric card."""
    sub_html = f'<div class="gsr-card-sub">{sub}</div>' if sub else ""
    st.markdown(
        f"""
        <div class="gsr-card">
            <div class="gsr-card-label">{label}</div>
            <div class="gsr-card-value">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_plotly(fig, height: int = 380, title: str = ""):
    """Apply consistent crisp typography and spacing to Plotly figures."""
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=14, color=PALETTE["navy"], family="Inter, sans-serif"),
            x=0.01,
            y=0.96,
            yanchor="top",
        )
        if title
        else None,
        height=height,
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", size=12, color=PALETTE["slate"]),
        margin=dict(l=48, r=24, t=74 if title else 36, b=44),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="left",
            x=0.0,
            font=dict(size=11),
        ),
        hovermode="x unified",
    )
    fig.update_xaxes(showgrid=False, linecolor=PALETTE["border"])
    fig.update_yaxes(gridcolor="#F1F5F9", linecolor=PALETTE["border"])
    return fig
