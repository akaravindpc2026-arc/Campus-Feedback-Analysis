# Campus Feedback Intelligence System

A complete Python project for analysing public student feedback using NLP, machine learning and an interactive dashboard.

## What is included

- `Campus_Feedback_Analysis_Final.ipynb` — polished end-to-end notebook (created alongside this README).
- `train_model.py` — downloads and prepares EduRABSA ASTE, trains and evaluates the sentiment model, and saves artefacts.
- `app.py` — Streamlit analytics dashboard with filters, charts, aspect summaries, prediction and CSV export.
- `DATASET_SOURCE.md` — dataset attribution, licence and limitations.
- `requirements.txt` — Python dependencies.
- `data/`, `models/`, `reports/` — generated after training.

## Run on Google Colab

1. Upload the notebook to https://colab.research.google.com/.
2. Run cells from top to bottom. The first setup cell installs the required packages; the data cell downloads the public dataset from Hugging Face.
3. The notebook saves the processed CSV files, model and evaluation report under `Campus_Feedback_Analysis_Project/`.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python train_model.py
streamlit run app.py
```

Open the local Streamlit URL printed in the terminal (usually http://localhost:8501).

## Data and responsible use

The public data consists of tertiary-education reviews, not a survey of one named campus. Refer to `DATASET_SOURCE.md` before presenting results. The model's review-level sentiment label is derived by majority vote from the provided aspect annotations; aspect summaries use the original annotations. Model scores are generated at runtime and should not be claimed before training completes. Do not upload identifiable or confidential student comments without institutional permission and appropriate anonymisation.
