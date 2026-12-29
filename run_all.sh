#!/usr/bin/env bash
# Reproduce the whole project end to end
set -euo pipefail
python src/generate_data.py
python src/build_database.py
python src/run_sql_analysis.py
python src/build_notebook.py
jupyter nbconvert --to notebook --execute --inplace notebooks/ticket_pricing_analysis.ipynb
echo "Done. Tableau extracts are in tableau/"
