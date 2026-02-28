import streamlit as st
import pandas as pd
import plotly.express as px
from google.oauth2 import service_account
from google.cloud import bigquery
import json

# 1. Setup & Connection

if "gcp_service_account" in st.secrets:
    info = dict(st.secrets["gcp_service_account"])
    credentials = service_account.Credentials.from_service_account_info(info)
    client = bigquery.Client(credentials=credentials, project=info["project_id"])
else:
    # THIS LINE MUST BE INDENTED (4 SPACES)
    client = bigquery.Client()
st.set_page_config(page_title="Swans Legal Analytics", layout="wide")

st.title("⚖️ Law Firm Growth Engine: Marketing ROI")
st.markdown("### Decision-Support for the Managing Partner")


# 2. Data Ingestion from BigQuery
@st.cache_data
def load_data():
    query = "SELECT * FROM `raw_marketing_data.fct_lead_performance`"
    return client.query(query).to_dataframe()


df = load_data()

# 3. High-Level KPI Row
total_spend = df['ad_spend'].sum()
total_fees = df['firm_fees'].sum()
roas = total_fees / total_spend if total_spend > 0 else 0
cac = total_spend / df['clio_id'].count() if df['clio_id'].count() > 0 else 0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Ad Spend", f"${total_spend:,.0f}")
col2.metric("Firm Fees (Revenue)", f"${total_fees:,.0f}")
col3.metric("ROAS", f"{roas:.2f}x", delta=f"{roas - 2.0:.2f} vs Target")
col4.metric("CAC", f"${cac:,.0f}")

st.divider()

# 4. Visualizations
left_col, right_col = st.columns(2)

with left_col:
    st.subheader("ROAS by Lead Source")
    source_perf = df.groupby('source').agg({
        'ad_spend': 'sum',
        'firm_fees': 'sum'
    }).reset_index()
    source_perf['roas'] = source_perf['firm_fees'] / source_perf['ad_spend']

    fig = px.bar(source_perf, x='source', y='roas', color='roas',
                 labels={'roas': 'Return on Ad Spend (x)'},
                 title="Where should we spend the next $10,000?")
    st.plotly_chart(fig, use_container_width=True)

with right_col:
    st.subheader("Revenue by Case Type")
    case_perf = df.groupby('case_type')['firm_fees'].sum().reset_index()
    fig2 = px.pie(case_perf, values='firm_fees', names='case_type', hole=0.4)
    st.plotly_chart(fig2, use_container_width=True)

# 5. Raw Data Drill-down
with st.expander("View Resolved 'Finalized Records' (Lead-to-Matter Join)"):
    st.dataframe(df[['clean_name', 'source', 'ad_spend', 'case_type', 'firm_fees']])
