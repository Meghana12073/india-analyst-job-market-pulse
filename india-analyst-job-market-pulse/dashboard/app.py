"""
India Data/Business/Product Analyst Job Market Pulse — Streamlit dashboard

Run: streamlit run dashboard/app.py
"""
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path(__file__).parent.parent / "data" / "job_market.db"

st.set_page_config(page_title="India Analyst Job Market Pulse", page_icon="📊", layout="wide")


@st.cache_data(ttl=3600)
def load_data():
    conn = sqlite3.connect(DB_PATH)
    postings = pd.read_sql("SELECT * FROM job_postings", conn)
    skills = pd.read_sql(
        "SELECT js.job_posting_id, js.skill, jp.search_city, jp.search_role, jp.scraped_date, jp.company "
        "FROM job_skills js JOIN job_postings jp ON jp.id = js.job_posting_id",
        conn,
    )
    conn.close()
    return postings, skills


postings, skills = load_data()

if postings.empty:
    st.error("No data yet. Run `python src/seed_demo_data.py` (demo) or `python src/fetch_jobs.py` (live) first.")
    st.stop()

latest_date = postings["scraped_date"].max()
is_demo = (postings["source"] == "demo").all()

st.title("📊 India Analyst Job Market Pulse")
st.caption(
    f"Data/Business/Product Analyst postings across 6 Indian cities · latest snapshot: {latest_date}"
)
if is_demo:
    st.warning(
        "⚠️ **This is illustrative demo data** (`src/seed_demo_data.py`), not live postings. "
        "Add a free Adzuna API key and run `python src/fetch_jobs.py` to replace it with the real thing. "
        "See README.md.",
        icon="⚠️",
    )

latest = postings[postings["scraped_date"] == latest_date]

# ---- KPI row ----
col1, col2, col3, col4 = st.columns(4)
col1.metric("Postings tracked (latest snapshot)", len(latest))
col2.metric("Unique companies", latest["company"].nunique())
col3.metric("Cities covered", latest["search_city"].nunique())
col4.metric("Weekly snapshots collected", postings["scraped_date"].nunique())

st.divider()

# ---- Skill demand ----
left, right = st.columns([3, 2])
with left:
    st.subheader("Top skills requested (latest snapshot)")
    latest_skill_ids = set(latest["id"])
    skill_counts = (
        skills[skills["job_posting_id"].isin(latest_skill_ids)]
        .groupby("skill")["job_posting_id"].nunique()
        .sort_values(ascending=False)
    )
    pct = (skill_counts / len(latest) * 100).round(1)
    chart_df = pd.DataFrame({"postings": skill_counts, "pct_of_postings": pct})
    st.bar_chart(chart_df["postings"])
    st.dataframe(chart_df, use_container_width=True)

with right:
    st.subheader("Role split")
    role_counts = latest["search_role"].value_counts()
    st.bar_chart(role_counts)

st.divider()

# ---- Salary bands ----
st.subheader("Estimated salary band by city (employer-stated only)")
stated = latest[(latest["salary_is_predicted"] == 0) & latest["salary_min"].notna() & latest["salary_max"].notna()].copy()
if not stated.empty:
    stated["mid_salary"] = (stated["salary_min"] + stated["salary_max"]) / 2
    city_salary = stated.groupby("search_city")["mid_salary"].median().sort_values(ascending=False)
    st.bar_chart(city_salary)
else:
    st.info("No employer-stated salary data in the latest snapshot yet.")

st.divider()

# ---- Postings volume trend ----
st.subheader("Postings volume over time, by role")
trend = postings.groupby(["scraped_date", "search_role"]).size().reset_index(name="postings")
trend_wide = trend.pivot(index="scraped_date", columns="search_role", values="postings").fillna(0)
st.line_chart(trend_wide)

st.divider()

# ---- Fastest-hiring companies (net new this week vs last) ----
st.subheader("Fastest-hiring companies (net new postings, latest week vs. prior week)")
dates_sorted = sorted(postings["scraped_date"].unique())
if len(dates_sorted) >= 2:
    this_week, last_week = dates_sorted[-1], dates_sorted[-2]
    ids_last_week = set(postings.loc[postings["scraped_date"] == last_week, "source_id"])
    this_week_df = postings[postings["scraped_date"] == this_week]
    net_new = this_week_df[~this_week_df["source_id"].isin(ids_last_week)]
    top_companies = net_new["company"].value_counts().head(15)
    st.bar_chart(top_companies)
else:
    st.info("Need at least 2 weekly snapshots to compute net-new postings. Keep the pipeline running.")

st.caption(
    "Built with a live-updating pipeline (Adzuna API → SQLite → GitHub Actions weekly cron). "
    "See sql/analysis_queries.sql for the underlying SQL and README.md for how to point this at real data."
)
