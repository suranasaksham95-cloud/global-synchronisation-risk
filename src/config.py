"""Central configuration for GSR Intelligence.

All paths, benchmark definitions, indicator metadata, and original research
constants are consolidated here so modules never rely on hardcoded magic values
or notebook global state.
"""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]

# Preserved original research artefacts (read-only)
ORIGINAL_RESEARCH_DIR = ROOT_DIR / "01_original_research"
ORIGINAL_EVIDENCE_DIR = ROOT_DIR / "02_experimental_evidence"
INSTRUCTIONS_DIR = ROOT_DIR / "03_antigravity_instructions"
ENERGY_GENERATOR_SCRIPT = (
    ORIGINAL_RESEARCH_DIR / "data_generation" / "create_energy_prices_clean.py"
)

# Data directories (separate raw downloads from processed tables)
DATA_DIR = ROOT_DIR / "GSR_Data"
RAW_DATA_DIR = DATA_DIR / "raw"
RAW_INDICATORS_DIR = RAW_DATA_DIR / "world_bank_indicators"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# Primary data files
ENERGY_WORKBOOK_PATH = RAW_DATA_DIR / "world_bank_energy_prices.xlsx"
ENERGY_PRICES_CLEAN_PATH = PROCESSED_DATA_DIR / "energy_prices_clean.csv"
WORLD_BANK_ENERGY_URL = (
    "https://thedocs.worldbank.org/en/doc/"
    "74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/"
    "CMO-Historical-Data-Monthly.xlsx"
)

# Output directory for generated reports, tables, and charts
OUTPUTS_DIR = ROOT_DIR / "outputs"
EVIDENCE_EXPORTS_DIR = OUTPUTS_DIR / "evidence_exports"

# Six energy benchmarks (exact World Bank CMO column names)
ENERGY_MARKETS: dict[str, str] = {
    "Brent": "Crude oil, Brent",
    "US_Gas": "Natural gas, US",
    "Europe_Gas": "Natural gas, Europe",
    "Australia_Coal": "Coal, Australian",
    "South_Africa_Coal": "Coal, South African **",
    "Japan_LNG": "Liquefied natural gas, Japan",
}

MARKET_LABELS: dict[str, str] = {
    "Crude oil, Brent": "Brent crude",
    "Natural gas, US": "US natural gas",
    "Natural gas, Europe": "European natural gas",
    "Coal, Australian": "Australian coal",
    "Coal, South African **": "South African coal",
    "Liquefied natural gas, Japan": "Japanese LNG",
}

# Family mappings — intentionally documented separately per research protocol:
# 1) Four-bucket family-balanced monthly GSR score (Step 25.2)
FOUR_BUCKET_FAMILIES: dict[str, list[str]] = {
    "Oil": ["Crude oil, Brent"],
    "Natural_Gas": ["Natural gas, US", "Natural gas, Europe"],
    "Coal": ["Coal, Australian", "Coal, South African **"],
    "LNG": ["Liquefied natural gas, Japan"],
}

# 2) Three-family annual modelling features (Step 80, LNG grouped into Natural Gas)
THREE_FAMILY_MAP: dict[str, list[str]] = {
    "Oil": ["Crude oil, Brent"],
    "Natural_Gas": [
        "Natural gas, US",
        "Natural gas, Europe",
        "Liquefied natural gas, Japan",
    ],
    "Coal": ["Coal, Australian", "Coal, South African **"],
}

# Study countries and sectors (original experimentally evaluated scope)
COUNTRIES: dict[str, str] = {
    "IND": "India",
    "JPN": "Japan",
    "ZAF": "South Africa",
}

EVALUATED_SECTORS: list[str] = ["Agriculture", "Manufacturing"]

# Original World Bank WDI indicator metadata
WORLD_BANK_INDICATORS: dict[str, dict[str, str]] = {
    "Energy_Dependency": {
        "code": "EG.IMP.CONS.ZS",
        "name": "Energy imports, net (% of energy use)",
        "unit": "% of energy use (negative values indicate net energy exporter)",
        "definition": (
            "Net energy imports are estimated as energy use less production, "
            "both measured in oil equivalents. A negative value indicates that "
            "the country is a net exporter."
        ),
        "role": "Original research exposure indicator (required)",
        "evaluated_in_original_models": "Yes",
        "date_range": "2000:2024",
    },
    "Manufacturing": {
        "code": "NV.IND.MANF.KN",
        "name": "Manufacturing, value added (constant LCU)",
        "unit": "Constant local currency units (LCU); used to compute annual % growth",
        "definition": (
            "Manufacturing value added (ISIC divisions 15-37) in constant local "
            "currency, representing real manufacturing output."
        ),
        "role": "Original research sector target (required)",
        "evaluated_in_original_models": "Yes",
        "date_range": "2000:2024",
    },
    "Agriculture": {
        "code": "NV.AGR.TOTL.KN",
        "name": "Agriculture, forestry, and fishing, value added (constant LCU)",
        "unit": "Constant local currency units (LCU); used to compute annual % growth",
        "definition": (
            "Agriculture, forestry, and fishing value added (ISIC divisions 1-3) "
            "in constant local currency, representing real agricultural output."
        ),
        "role": "Original research sector target (required)",
        "evaluated_in_original_models": "Yes",
        "date_range": "2000:2024",
    },
    "Transportation": {
        "code": "NV.SRV.TRAN.KN",
        "name": "Transport services / value added (constant LCU) — legacy config indicator",
        "unit": "Constant local currency units (LCU)",
        "definition": (
            "Listed in the initial notebook configuration (Cell 3 / Step 40), "
            "but NOT validated or included in the final reported experiments "
            "due to limited cross-country availability."
        ),
        "role": "Exploratory configuration check only (NOT validated in final models)",
        "evaluated_in_original_models": "No",
        "date_range": "2000:2024",
    },
}

WORLD_BANK_API_BASE = "https://api.worldbank.org/v2"

# Chronological split parameters matching the original study
ENERGY_TRAIN_FRACTION = 0.80
SHOCK_QUANTILE = 0.95
ECONOMIC_PANEL_START_YEAR = 2002
ECONOMIC_PANEL_END_YEAR = 2024
MODEL_TRAIN_END_YEAR = 2017
MODEL_TEST_START_YEAR = 2018
