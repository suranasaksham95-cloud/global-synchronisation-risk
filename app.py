"""GSR Intelligence — Streamlit Dashboard Entrypoint (EMERGE 2027 5-Country Edition).

Run locally:
    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from dashboard.pages import (
    render_country_sector_page,
    render_energy_page,
    render_evidence_page,
    render_extensions_page,
    render_lead_lag_page,
    render_overview_page,
    render_prediction_lab_page,
    render_reproducibility_page,
)
from dashboard.theme import apply_app_theme
from src.pipeline import run_full_pipeline

st.set_page_config(
    page_title="GSR Intelligence — Global Synchronisation Risk (EMERGE 2027)",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_app_theme()


@st.cache_data(show_spinner="Loading GSR analytics, five-country datasets & trained Ridge models...")
def load_pipeline_results() -> dict:
    return run_full_pipeline(ensure_data=False, export_outputs=False)


def main() -> None:
    st.sidebar.markdown("## GSR INTELLIGENCE")
    st.sidebar.caption("Global Synchronisation Risk · EMERGE 2027 Edition")
    st.sidebar.markdown("---")

    page = st.sidebar.radio(
        "Navigation",
        options=[
            "Research Overview",
            "Global Energy Intelligence",
            "Synchronisation Analysis",
            "Five-Country Risk Analysis",
            "AI Model Laboratory",
            "Historical Verification",
            "Uncertainty Analysis",
            "Research Evidence",
        ],
    )

    st.sidebar.markdown("---")
    st.sidebar.caption(
        "**Country Coverage**\n"
        "- Original v1: `IND`, `JPN`, `ZAF`\n"
        "- Expansion v2: `USA`, `CHN`\n\n"
        "**Data Sources**\n"
        "- World Bank CMO Monthly Prices\n"
        "- World Bank WDI API (2000–2024)\n\n"
        "**Scope Safeguards**\n"
        "- Agriculture & Manufacturing only\n"
        "- CHN Manufacturing & Transportation unavailable in WDI\n"
        "- Associations are non-causal"
    )

    if st.sidebar.button("Recompute Pipeline & Exports"):
        st.cache_data.clear()
        run_full_pipeline(ensure_data=False, export_outputs=True)
        st.sidebar.success("Pipeline recomputed and evidence exported.")

    try:
        data = load_pipeline_results()
    except FileNotFoundError as exc:
        st.error(
            f"Required processed dataset missing: {exc}\n\n"
            "Run `python -m src.data_pipeline` and `python -m src.five_country_pipeline` "
            "with internet access to regenerate authentic World Bank datasets."
        )
        st.stop()

    page_map = {
        "Research Overview": render_overview_page,
        "Global Energy Intelligence": render_energy_page,
        "Synchronisation Analysis": render_lead_lag_page,
        "Five-Country Risk Analysis": render_country_sector_page,
        "AI Model Laboratory": render_prediction_lab_page,
        "Historical Verification": render_reproducibility_page,
        "Uncertainty Analysis": render_extensions_page,
        "Research Evidence": render_evidence_page,
    }
    page_map[page](data)


if __name__ == "__main__":
    main()
