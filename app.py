
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Algeria Economic Monitor",
    page_icon="🇩🇿",
    layout="wide"
)

economy = pd.read_csv("algeria_economy.csv")

st.title("🇩🇿 Algeria Economic Monitor")
st.caption("Macroeconomic analysis | 2000–2025 | World Bank WDI")

latest = economy.iloc[-1]

c1, c2, c3, c4 = st.columns(4)

c1.metric("GDP", f"${latest['GDP_Billion_USD']:.2f}B")
c2.metric("GDP Growth", f"{latest['GDP_Growth']:.2f}%")
c3.metric("Inflation", f"{latest['Inflation']:.2f}%")
c4.metric("Unemployment", f"{latest['Unemployment']:.2f}%")

years = st.sidebar.slider(
    "Select period", 2000, 2025, (2000, 2025)
)

filtered = economy[
    economy["Year"].between(*years)
]

indicators = {
    "GDP (Billion USD)": "GDP_Billion_USD",
    "GDP Growth (%)": "GDP_Growth",
    "Inflation (%)": "Inflation",
    "Unemployment (%)": "Unemployment",
    "GDP per Capita (USD)": "GDP_Per_Capita",
    "Oil Rents (% of GDP)": "Oil_Rents"
}

selected = st.selectbox(
    "Select economic indicator",
    list(indicators.keys())
)

fig = px.line(
    filtered,
    x="Year",
    y=indicators[selected],
    markers=True,
    template="plotly_dark",
    labels={indicators[selected]: selected}
)

st.plotly_chart(fig, use_container_width=True)

st.subheader("Economic Dataset")
st.dataframe(
    filtered.drop(columns=["GDP_USD"]).round(2),
    hide_index=True
)

st.caption("Source: World Bank, World Development Indicators.")
