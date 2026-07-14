"""
Company Funnel — Live Dashboard (Streamlit)
--------------------------------------------
Run with:  streamlit run app.py

Lets you pick a company from a dropdown and see its funnel update live,
with stage counts, conversion rates, and a chart — a genuinely "live" view
rather than a static image.
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

from company_funnel import FUNNEL_STAGES, load_data, build_funnel

st.set_page_config(page_title="PlaceMux — Company Funnel", layout="wide")

st.title("PlaceMux — Company Funnel View")
st.caption("Search & Discovery · Task 3 · Company-side hiring funnel")

# ---- Load and process data ----
data = load_data("company_funnel_dataset.csv")
funnel = build_funnel(data)

# ---- Company selector ----
companies = funnel["company_name"].unique().tolist()
selected = st.selectbox("Select a company", companies)

sub = funnel[funnel["company_name"] == selected].copy()

# ---- Top-line metrics ----
top_count = sub.iloc[0]["count"]
hired_count = sub.iloc[-1]["count"]
overall_conv = round((hired_count / top_count * 100), 1) if top_count else 0

col1, col2, col3 = st.columns(3)
col1.metric("Candidates who viewed the job", int(top_count))
col2.metric("Candidates hired", int(hired_count))
col3.metric("Overall conversion", f"{overall_conv}%")

# ---- Funnel chart ----
fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(sub["stage"].astype(str), sub["count"], color="#4C72B0")
ax.invert_yaxis()
ax.set_xlabel("Candidates")
ax.set_title(f"{selected} — Funnel")
for i, (count, pct) in enumerate(zip(sub["count"], sub["conv_vs_top_%"])):
    ax.text(count, i, f"  {count} ({pct}%)", va="center")
st.pyplot(fig)

# ---- Stage table ----
st.subheader("Stage-by-stage breakdown")
st.dataframe(
    sub[["stage", "count", "conv_vs_prev_%", "conv_vs_top_%"]]
    .rename(columns={
        "stage": "Stage",
        "count": "Candidates",
        "conv_vs_prev_%": "Conversion vs Previous Stage (%)",
        "conv_vs_top_%": "Conversion vs Top of Funnel (%)",
    })
    .reset_index(drop=True)
)

# ---- All companies comparison ----
st.subheader("Compare all companies")
pivot = funnel.pivot(index="stage", columns="company_name", values="count")
st.bar_chart(pivot)
