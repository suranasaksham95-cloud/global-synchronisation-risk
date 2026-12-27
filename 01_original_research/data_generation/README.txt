MISSING DATASET REGENERATION

The original Colab notebook creates GSR_Data/processed/energy_prices_clean.csv in its data-cleaning step. The saved Library package contained the notebook and evidence, but not that generated CSV itself.

To recreate it, run from the extracted package:
  python -m pip install pandas openpyxl requests
  python 01_original_research/data_generation/create_energy_prices_clean.py

Internet access is required to retrieve the World Bank Commodity Markets monthly workbook. The script follows the original notebook's workbook sheet, header extraction, date filtering, numeric conversion and chronological sorting. It does not fabricate data.

Expected historical output recorded by the notebook: 803 rows x 72 columns, January 1960 through November 2026. The live source may be updated, so verify the actual shape and date range printed on execution rather than forcing these values.
