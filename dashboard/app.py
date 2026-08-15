"""
STEP 5 -- Interactive Dashboard (Streamlit)

Pages:
  - Home: platform overview, universe stats
  - Company Research: statements, ratios, price chart, red flags, insights
  - Company Comparison: side-by-side ratio table + radar chart
  - Sector Benchmark: sector-level averages and rankings

Run with: streamlit run dashboard/app.py
"""
import sys
from pathlib import Path
import streamlit as st #type: ignore
import pandas as pd
import plotly.express as px #type: ignore
import plotly.graph_objects as go #type: ignore
from sqlalchemy import create_engine, text #type: ignore

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python" / "analytics"))
from comparison_engine import compare_companies, sector_benchmark, detect_red_flags, generate_insights #type: ignore

import os
DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/fros"
)  # localhost default preserves local-dev behavior; docker-compose overrides
   # this to point at the "db" service instead, since containers can't reach
   # each other via localhost -- each has its own network namespace.
ENGINE = create_engine(DATABASE_URL)
st.set_page_config(page_title="FROS — Financial Research Operating System", layout="wide")


@st.cache_data(ttl=300)
def load_companies():
    return pd.read_sql("SELECT * FROM companies ORDER BY ticker", ENGINE)


@st.cache_data(ttl=300)
def load_ratios():
    q = """SELECT c.ticker, c.company_name, c.sector, r.*
           FROM financial_ratios r JOIN companies c ON c.company_id=r.company_id"""
    return pd.read_sql(q, ENGINE)


@st.cache_data(ttl=300)
def load_health():
    q = """SELECT c.ticker, c.company_name, c.sector, h.*
           FROM financial_health_score h JOIN companies c ON c.company_id=h.company_id"""
    return pd.read_sql(q, ENGINE)


@st.cache_data(ttl=300)
def load_prices(ticker):
    q = text("""SELECT sp.price_date, sp.close_price FROM stock_prices sp
            JOIN companies c ON c.company_id = sp.company_id
            WHERE c.ticker = :ticker ORDER BY sp.price_date""")
    return pd.read_sql(q, ENGINE, params={"ticker": ticker}, parse_dates=["price_date"])


@st.cache_data(ttl=300)
def load_statements(ticker):
    q = text("""SELECT i.fiscal_year, i.revenue, i.net_income, i.eps_diluted,
                   b.total_assets, b.total_equity, cf.free_cash_flow
            FROM income_statement i
            JOIN companies c ON c.company_id = i.company_id
            JOIN balance_sheet b ON b.company_id = i.company_id AND b.fiscal_year = i.fiscal_year
            JOIN cash_flow_statement cf ON cf.company_id = i.company_id AND cf.fiscal_year = i.fiscal_year
            WHERE c.ticker = :ticker ORDER BY i.fiscal_year""")
    return pd.read_sql(q, ENGINE, params={"ticker": ticker})


companies = load_companies()
ratios = load_ratios()
health = load_health()

st.sidebar.title("FROS")
st.sidebar.caption("Financial Research Operating System")
page = st.sidebar.radio("Navigate", ["Home", "Company Research", "Company Comparison", "Sector Benchmark"])
YEAR = 2024

# ============================================================
if page == "Home":
    st.title("Financial Research Operating System")
    st.caption("An internal Bloomberg/Capital IQ-style research platform — Version 1")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Companies Tracked", len(companies))
    c2.metric("Sectors", companies.sector.nunique())
    c3.metric("Fiscal Years", "2020–2024")
    c4.metric("Price History", "2022–2024 (daily)")

    st.subheader("Universe")
    st.dataframe(companies[["ticker", "company_name", "sector", "industry", "exchange"]],
                 use_container_width=True, hide_index=True)

    st.subheader(f"Health Score Leaderboard — FY{YEAR}")
    hy = health[health.fiscal_year == YEAR].sort_values("overall_score", ascending=False)
    fig = px.bar(hy, x="ticker", y="overall_score", color="rating",
                 title=f"Overall Financial Health Score by Company (FY{YEAR})",
                 color_discrete_map={"Excellent": "#1a7f37", "Strong": "#4caf50",
                                      "Average": "#ffb020", "Weak": "#ff6b35", "Poor": "#d32f2f"})
    st.plotly_chart(fig, use_container_width=True)

# ============================================================
elif page == "Company Research":
    st.title("Company Research")
    ticker = st.selectbox("Select company", companies.ticker, format_func=lambda t: f"{t} — {companies[companies.ticker==t].company_name.iloc[0]}")
    year = st.selectbox("Fiscal year", sorted(ratios.fiscal_year.unique(), reverse=True))

    r = compare_companies([ticker], year)
    if r.empty:
        st.warning("No data for this selection.")
    else:
        r = r.iloc[0]
        h = health[(health.ticker == ticker) & (health.fiscal_year == year)].iloc[0]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Net Margin", f"{r.net_margin*100:.1f}%")
        c2.metric("ROE", f"{r.roe*100:.1f}%")
        c3.metric("Revenue Growth YoY", f"{r.revenue_growth_yoy*100:.1f}%" if pd.notna(r.revenue_growth_yoy) else "N/A")
        c4.metric("Health Score", f"{h.overall_score}/100", h.rating)

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Financial History")
            stmt = load_statements(ticker)
            fig = px.bar(stmt, x="fiscal_year", y=["revenue", "net_income"], barmode="group",
                         title="Revenue vs Net Income")
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.subheader("Stock Price (2022–2024)")
            px_df = load_prices(ticker)
            fig2 = px.line(px_df, x="price_date", y="close_price", title=f"{ticker} Close Price")
            st.plotly_chart(fig2, use_container_width=True)

        st.subheader("Ratio Detail")
        display_cols = ["gross_margin", "operating_margin", "net_margin", "roe", "roa",
                         "current_ratio", "quick_ratio", "debt_to_equity", "interest_coverage",
                         "asset_turnover", "fcf_margin", "pe_ratio", "ps_ratio"]
        st.dataframe(r[display_cols].to_frame("Value").T, use_container_width=True)

        col3, col4 = st.columns(2)
        with col3:
            st.subheader("Sector Comparison Insights")
            for i in generate_insights(ticker, year):
                st.write("•", i)
        with col4:
            st.subheader("Red Flags")
            for f in detect_red_flags(ticker, year):
                st.write("⚠️" if "No material" not in f else "✅", f)

# ============================================================
elif page == "Company Comparison":
    st.title("Company Comparison")
    tickers = st.multiselect("Select companies to compare", companies.ticker, default=list(companies.ticker[:3]))
    year = st.selectbox("Fiscal year", sorted(ratios.fiscal_year.unique(), reverse=True))

    if len(tickers) >= 2:
        cmp = compare_companies(tickers, year)
        st.dataframe(cmp[["net_margin", "roe", "roa", "current_ratio", "debt_to_equity",
                           "revenue_growth_yoy", "pe_ratio", "ps_ratio"]], use_container_width=True)

        radar_metrics = ["net_margin", "roe", "roa", "current_ratio", "revenue_growth_yoy"]
        fig = go.Figure()
        for t in tickers:
            row = cmp.loc[t]
            vals = [row[m] for m in radar_metrics]
            fig.add_trace(go.Scatterpolar(r=vals, theta=radar_metrics, fill='toself', name=t))
        fig.update_layout(title="Ratio Comparison (Radar)", polar=dict(radialaxis=dict(visible=True)))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Select at least 2 companies to compare.")

# ============================================================
elif page == "Sector Benchmark":
    st.title("Sector Benchmark")
    sector = st.selectbox("Select sector", sorted(companies.sector.unique()))
    year = st.selectbox("Fiscal year", sorted(ratios.fiscal_year.unique(), reverse=True))

    bench = sector_benchmark(sector, year)
    st.subheader(f"{sector} — Sector Averages, FY{year}")
    st.dataframe(bench[["net_margin", "roe", "roa", "current_ratio", "debt_to_equity",
                         "revenue_growth_yoy", "pe_ratio"]].to_frame("Sector Avg").T,
                 use_container_width=True)

    peers = ratios[(ratios.sector == sector) & (ratios.fiscal_year == year)].sort_values("net_margin", ascending=False)
    fig = px.bar(peers, x="ticker", y="net_margin", title=f"Net Margin — {sector} peers (FY{year})")
    st.plotly_chart(fig, use_container_width=True)
