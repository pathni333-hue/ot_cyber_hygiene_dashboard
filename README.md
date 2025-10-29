
# OT Cyber Hygiene Self-Assessment Dashboard

This Streamlit app provides a simple OT-friendly self-assessment for cyber hygiene domains like patching, access, backups, segmentation, and monitoring.
Features:
- Interactive questionnaire (1-5 scoring)
- Domain scores and overall hygiene percentage (0-100%)
- Radar chart visualization and improvement roadmap
- PDF export of the summary report
- Configurable questions and recommendations via control_library.json

## Run locally
pip install -r requirements.txt
streamlit run app.py

## Deploy to Streamlit Cloud
1. Push repository to GitHub.
2. Go to https://streamlit.io/cloud and create a new app from your repo.
3. Choose app.py as the entrypoint and deploy.
