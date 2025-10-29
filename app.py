import streamlit as st
import pandas as pd
import json
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go
from fpdf import FPDF
from io import BytesIO

st.set_page_config(page_title="OT Cyber Hygiene Self-Assessment", layout="wide")
st.title("🩺 OT Cyber Hygiene Self-Assessment Dashboard")
st.write("Assess core OT cyber hygiene controls (patches, credentials, backups, segmentation) and generate a maturity report mapped to ISA/IEC 62443-2-1 or NIST CSF.")

# Load control library
LIB_PATH = Path("control_library.json")
if not LIB_PATH.exists():
    st.error("control_library.json missing. Please ensure the file is present.")
    st.stop()

with open(LIB_PATH, "r", encoding="utf-8") as f:
    control_lib = json.load(f)

# Sidebar inputs
st.sidebar.header("Assessment Controls")
site_name = st.sidebar.text_input("Site / Plant name", value="Demo Plant")
framework = st.sidebar.selectbox("Framework mapping", ["ISA/IEC 62443-2-1", "NIST CSF"])
st.sidebar.markdown("Rate each question 1 (Poor) to 5 (Excellent).")
st.sidebar.markdown("---")

# Build form
responses = {}
st.header("Assessment Questions")
for domain, data in control_lib.items():
    st.subheader(domain)
    st.write(f"*Framework mapping:* {data.get('Framework')}")
    with st.container():
        cols = st.columns(3)
        q_responses = []
        for idx, q in enumerate(data.get("Questions", [])):
            key = f"{domain}_{idx}"
            score = cols[idx % 3].slider(q, 1, 5, 3, key=key)
            responses[key] = {"domain": domain, "question": q, "score": score}
            q_responses.append(score)
    st.write("---")

# Compute scores
df_rows = []
domain_scores = {}
for k, v in responses.items():
    domain = v['domain']
    domain_scores.setdefault(domain, []).append(v['score'])
for domain, scores in domain_scores.items():
    avg = sum(scores) / len(scores)
    pct = round((avg - 1) / 4 * 100, 1)  # normalize 1-5 to 0-100%
    domain_scores[domain] = {"avg": round(avg,2), "pct": pct}

overall_pct = round(sum(d["pct"] for d in domain_scores.values()) / len(domain_scores),1) if domain_scores else 0

# Color mapping
def color_for_pct(p):
    if p >= 70: return "green"
    if p >= 40: return "orange"
    return "red"

# Display overview
st.sidebar.markdown("---")
st.sidebar.metric("Overall Hygiene", f"{overall_pct}%", delta=None)

st.subheader("Scorecard")
score_df = pd.DataFrame([{"Domain": d, "Avg_Score": domain_scores[d]["avg"], "Pct": domain_scores[d]["pct"], "Color": color_for_pct(domain_scores[d]["pct"])} for d in domain_scores])
st.dataframe(score_df.sort_values("Pct", ascending=False), use_container_width=True)

# Radar chart
st.subheader("Hygiene Radar")
if score_df.shape[0] > 0:
    fig = go.Figure()
    categories = list(score_df["Domain"]) + [list(score_df["Domain"])[0]]
    values = list(score_df["Pct"]) + [list(score_df["Pct"])[0]]
    fig.add_trace(go.Scatterpolar(r=values, theta=categories, fill='toself', name='Hygiene %'))
    fig.update_layout(polar=dict(radialaxis=dict(range=[0,100])), showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

# Improvement roadmap (top 3 lowest domains)
st.subheader("Improvement Roadmap")
if score_df.shape[0] > 0:
    worst = score_df.nsmallest(3, "Pct")
    roadmap = []
    for _, r in worst.iterrows():
        domain = r["Domain"]
        recommended = control_lib.get(domain, {}).get("Recommendations", ["Review controls and implement improvements."])
        roadmap.append({"Domain": domain, "Current_Pct": r["Pct"], "Recommended_Action": recommended[0]})
    roadmap_df = pd.DataFrame(roadmap)
    st.table(roadmap_df)

# Export PDF
def create_pdf(site, framework_name, overall, score_table, roadmap_table):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 8, f"OT Cyber Hygiene Report - {site}", ln=True)
    pdf.cell(0, 6, f"Framework: {framework_name}", ln=True)
    pdf.cell(0, 6, f"Overall Hygiene: {overall}%", ln=True)
    pdf.ln(4)
    pdf.cell(0, 6, "Domain Scores:", ln=True)
    for _, row in score_table.iterrows():
        pdf.cell(0, 6, f"- {row['Domain']}: {row['Pct']}% (Avg Score {row['Avg_Score']})", ln=True)
    pdf.ln(4)
    pdf.cell(0, 6, "Improvement Roadmap:", ln=True)
    for _, row in roadmap_table.iterrows():
        pdf.multi_cell(0, 6, f"- {row['Domain']}: {row['Recommended_Action']} (Current {row['Current_Pct']}%)")
    # output bytes
    from io import BytesIO
    buf = BytesIO()
    pdf.output(buf)
    buf.seek(0)
    return buf

st.subheader("Export Report")
if st.button("Generate PDF Report"):
    if score_df.shape[0] == 0:
        st.warning("No scores to report. Complete at least one domain.")
    else:
        pdf_buf = create_pdf(site_name, framework, overall_pct, score_df, roadmap_df)
        st.download_button("Download PDF Report", data=pdf_buf, file_name=f"{site_name}_hygiene_report.pdf", mime="application/pdf")

st.markdown("---")
st.info("Tip: adjust question wording or weights in control_library.json to match your site's policies.")