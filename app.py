"""Algeria Economic Monitor — annual macroeconomic indicators."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Algeria Economic Monitor",
    page_icon="🇩🇿",
    layout="wide",
)

GREEN = "#087443"
RED = "#BB303D"
INK = "#173C30"
GRID = "#E4EBE7"

st.markdown(
    """
    <style>
      [data-testid="stSidebar"] {background: rgba(8,116,67,.07);}
      [data-testid="stMetric"] {
        border: 1px solid rgba(8,116,67,.22);
        border-top: 3px solid #087443;
        border-radius: 10px;
        padding: 14px 16px;
      }
      h1 {letter-spacing: -0.035em;}
    </style>
    """,
    unsafe_allow_html=True,
)

INDICATORS = {
    "GDP (current US$ billions)": "GDP_Billion_USD",
    "Real GDP growth (%)": "GDP_Growth",
    "Inflation (%)": "Inflation",
    "Unemployment (%)": "Unemployment",
    "GDP per capita (current US$)": "GDP_Per_Capita",
    "Oil rents (% of GDP)": "Oil_Rents",
}
COLORS = {
    "GDP_Billion_USD": GREEN,
    "GDP_Growth": GREEN,
    "Inflation": RED,
    "Unemployment": "#B66C22",
    "GDP_Per_Capita": "#167B83",
    "Oil_Rents": "#806237",
}
RELATIONSHIPS = {
    "GDP_Growth": "GDP growth",
    "Inflation": "Inflation",
    "Unemployment": "Unemployment",
    "Oil_Rents": "Oil rents",
}

@st.cache_data
def load_data():
    path = Path(__file__).resolve().parent / "algeria_economy.csv"
    df = pd.read_csv(path)
    return df.sort_values("Year").reset_index(drop=True)

def style_figure(fig):
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color=INK, size=13),
        margin=dict(l=15, r=20, t=35, b=15),
        hoverlabel=dict(bgcolor="white", font_color=INK),
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID)
    return fig

def safe_corr(data, x, y):
    pairs = data[[x, y]].dropna()
    if len(pairs) < 3 or pairs[x].nunique() < 2 or pairs[y].nunique() < 2:
        return None, len(pairs)
    return pairs[x].corr(pairs[y]), len(pairs)

economy = load_data()
first_year = int(economy["Year"].min())
last_year = int(economy["Year"].max())

st.sidebar.header("Explore the economy")
start, end = st.sidebar.slider(
    "Select period",
    first_year,
    last_year,
    (first_year, last_year),
)
filtered = economy[economy["Year"].between(start, end)]
st.sidebar.caption(
    "The period filter applies to charts, the correlation matrix and the data table. "
    "The headline metrics always show the most recent available year."
)

st.title("🇩🇿 Algeria Economic Monitor")
st.caption(f"Annual macroeconomic indicators · {first_year}–{last_year} · World Bank WDI")

latest = economy.iloc[-1]
st.subheader(f"{last_year} snapshot")
c1, c2, c3, c4 = st.columns(4)
c1.metric("GDP · current US$", f"${latest['GDP_Billion_USD']:,.2f}B")
c2.metric("Real GDP growth", f"{latest['GDP_Growth']:.2f}%")
c3.metric("Inflation", f"{latest['Inflation']:.2f}%")
c4.metric("Unemployment", f"{latest['Unemployment']:.2f}%")

overview, analysis, dataset = st.tabs(
    ["Economic trends", "Relationships & findings", "Dataset & sources"]
)

with overview:
    st.subheader(f"Economic trends · {start}–{end}")
    selected = st.selectbox("Select economic indicator", list(INDICATORS))
    col = INDICATORS[selected]
    values = filtered[["Year", col]].dropna()

    if values.empty:
        st.info("No published observations for this indicator in the selected period.")
    else:
        fig = px.line(
            values,
            x="Year",
            y=col,
            markers=True,
            labels={"Year": "Year", col: selected},
        )
        fig.update_traces(
            line=dict(color=COLORS[col], width=3),
            marker=dict(size=7),
            hovertemplate="%{x}: %{y:,.2f}<extra></extra>",
        )
        fig.update_layout(height=410, hovermode="x unified")
        fig.update_xaxes(tickformat="d")
        st.plotly_chart(style_figure(fig), use_container_width=True)

        if col == "GDP_Billion_USD" or col == "GDP_Per_Capita":
            st.caption("Current-dollar GDP is affected by price and exchange-rate changes.")
        if col == "Oil_Rents":
            st.caption(f"Oil rents are available through {int(economy.loc[economy[col].notna(), 'Year'].max())}. "
                       "Missing years are excluded from the chart.")

        a, b, c = st.columns(3)
        a.metric("Observations", f"{len(values)} of {len(filtered)}")
        b.metric("Period average", f"{values[col].mean():,.2f}")
        c.metric("Period range", f"{values[col].min():,.2f} – {values[col].max():,.2f}")

with analysis:
    st.subheader("Correlation between economic indicators")
    complete = filtered.dropna(subset=list(RELATIONSHIPS))
    n = len(complete)
    if n >= 3:
        corr = complete[list(RELATIONSHIPS)].corr().rename(
            index=RELATIONSHIPS, columns=RELATIONSHIPS
        )
        fig_corr = px.imshow(
            corr,
            zmin=-1,
            zmax=1,
            color_continuous_scale=[[0, "#B94049"], [0.5, "#F8FAF8"], [1, GREEN]],
            text_auto=".2f",
            aspect="auto",
        )
        fig_corr.update_layout(height=360, coloraxis_colorbar_title="Pearson r")
        st.plotly_chart(style_figure(fig_corr), use_container_width=True)
        st.caption(
            f"{n} complete annual observations ({int(complete.Year.min())}–"
            f"{int(complete.Year.max())}). Every coefficient uses the same observations."
        )
    else:
        st.info("Choose a period with at least three years of complete indicator data.")

    st.subheader("Oil rents and real GDP growth")
    r, n_pairs = safe_corr(filtered, "Oil_Rents", "GDP_Growth")
    scatter_data = filtered.dropna(subset=["Oil_Rents", "GDP_Growth"])
    if r is not None:
        st.metric("Selected-period Pearson correlation", f"{r:+.2f}")
    if not scatter_data.empty:
        scatter = px.scatter(
            scatter_data,
            x="Oil_Rents",
            y="GDP_Growth",
            hover_name="Year",
            labels={
                "Oil_Rents": "Oil rents (% of GDP)",
                "GDP_Growth": "Real GDP growth (%)",
            },
        )
        scatter.update_traces(marker=dict(color=GREEN, size=10, opacity=0.8))
        scatter.update_layout(height=360)
        st.plotly_chart(style_figure(scatter), use_container_width=True)
        st.caption(f"{n_pairs} paired annual observations.")

    st.subheader("Sensitivity to the 2020 observation")
    st.caption("Full available historical sample, independent of the period filter.")
    full_r, n_full = safe_corr(economy, "Oil_Rents", "GDP_Growth")
    excluded_r, n_excluded = safe_corr(
        economy[economy["Year"] != 2020], "Oil_Rents", "GDP_Growth"
    )
    if full_r is not None and excluded_r is not None:
        left, right = st.columns(2)
        left.metric("Including 2020", f"{full_r:+.2f}", help=f"{n_full} observations")
        right.metric("Excluding 2020", f"{excluded_r:+.2f}", help=f"{n_excluded} observations")
        st.info(
            "The relationship is weaker when 2020 is excluded. "
            "This illustrates how exceptional observations can influence sample correlations. "
            "Correlation is descriptive and does not establish causality."
        )

with dataset:
    st.subheader("Economic dataset")
    display = filtered[["Year", *INDICATORS.values()]].rename(
        columns={value: key for key, value in INDICATORS.items()}
    )
    st.dataframe(
        display,
        hide_index=True,
        use_container_width=True,
        column_config={
            title: st.column_config.NumberColumn(format="%.2f")
            for title in INDICATORS
        },
    )

    st.download_button(
        "Download filtered CSV",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="algeria_economy_filtered.csv",
        mime="text/csv",
    )

    st.subheader("Data coverage")
    coverage = pd.DataFrame({
        "Indicator": list(INDICATORS),
        "Available years": [int(filtered[c].notna().sum()) for c in INDICATORS.values()],
        "Missing years": [int(filtered[c].isna().sum()) for c in INDICATORS.values()],
    })
    st.dataframe(coverage, hide_index=True, use_container_width=True)
    st.markdown(
        "[World Bank — World Development Indicators](https://data.worldbank.org/country/algeria) · "
        "Annual observations, last updated December 16, 2026 in the original export. "
        "Missing observations are retained. Oil rents measure estimated oil production value "
        "less production costs as a share of GDP. Unemployment uses modeled ILO estimates."
    )
