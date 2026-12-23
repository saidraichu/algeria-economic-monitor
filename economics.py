"""World Bank data retrieval and statistical functions for AEM V3."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from urllib.parse import urlencode
from urllib.request import urlopen, Request

import numpy as np
import pandas as pd
from scipy import stats

INDICATORS = {
    "GDP_Billion_USD": ("NY.GDP.MKTP.CD", "GDP (current US$ billions)", "PIB (milliards $ US courants)", 1e9),
    "GDP_Growth": ("NY.GDP.MKTP.KD.ZG", "Real GDP growth (%)", "Croissance réelle du PIB (%)", 1),
    "Inflation": ("FP.CPI.TOTL.ZG", "Inflation, CPI (%)", "Inflation, IPC (%)", 1),
    "Unemployment": ("SL.UEM.TOTL.ZS", "Unemployment (%)", "Chômage (%)", 1),
    "GDP_Per_Capita": ("NY.GDP.PCAP.CD", "GDP per capita (current US$)", "PIB par habitant ($ US courants)", 1),
    "Oil_Rents": ("NY.GDP.PETR.RT.ZS", "Oil rents (% of GDP)", "Rentes pétrolières (% du PIB)", 1),
}
COLUMNS = ["Country", "Year", "Indicator", "Value", "Source"]
COUNTRIES = {
    "DZA": ("Algeria", "Algérie"), "MAR": ("Morocco", "Maroc"),
    "TUN": ("Tunisia", "Tunisie"), "EGY": ("Egypt", "Égypte"),
    "ZAF": ("South Africa", "Afrique du Sud"), "NGA": ("Nigeria", "Nigéria"),
    "SAU": ("Saudi Arabia", "Arabie saoudite"), "ARE": ("United Arab Emirates", "Émirats arabes unis"),
    "TUR": ("Türkiye", "Turquie"), "FRA": ("France", "France"),
    "USA": ("United States", "États-Unis"), "CHN": ("China", "Chine"),
    "BRA": ("Brazil", "Brésil"), "IND": ("India", "Inde"),
    "DEU": ("Germany", "Allemagne"), "NOR": ("Norway", "Norvège"),
    "QAT": ("Qatar", "Qatar"), "WLD": ("World", "Monde")
}

def snapshot(path):
    raw = pd.read_csv(path)
    data = raw.melt(id_vars="Year", value_vars=list(INDICATORS),
                    var_name="Indicator", value_name="Value")
    data["Country"] = "DZA"
    data["Source"] = "CSV"
    return data[COLUMNS].dropna(subset=["Value"])


def fetch_series(countries, key, first=2000, last=None, opener=urlopen):
    code, _, _, scale = INDICATORS[key]
    last = last or datetime.now(timezone.utc).year
    base = "https://api.worldbank.org/v2/country/" + ";".join(countries) + "/indicator/" + code
    rows, page = [], 1
    while True:
        url = base + "?" + urlencode({"format":"json", "source":2, "date":f"{first}:{last}", "per_page":1000,"page":page})
        with opener(Request(url, headers={"User-Agent":"AlgeriaEconomicMonitor/3"}), timeout=10) as response:
            body = json.load(response)
        if not isinstance(body, list) or len(body) != 2 or not isinstance(body[1], list) or not isinstance(body[0], dict):
            raise ValueError("Unexpected World Bank response")
        for item in body[1]:
            country = item.get("countryiso3code")
            value = item.get("value")
            if country in countries and value is not None and item.get("obs_status") != "F":
                value = float(value) / scale
                if np.isfinite(value):
                    rows.append((country, int(item["date"]), key, value, "WDI API"))
        if page >= int(body[0].get("pages", 1)):
            break
        page += 1
    return pd.DataFrame(rows, columns=COLUMNS)


def refresh(countries, keys):
    results, failures = [], []
    def work(key):
        try:
            return key, fetch_series(countries, key)
        except (OSError, ValueError, TypeError, KeyError) as error:
            return key, str(error)
    with ThreadPoolExecutor(max_workers=6) as pool:
        for key, result in pool.map(work, keys):
            if isinstance(result, str):
                failures.append(key)
            else:
                results.append(result)
    live = pd.concat(results, ignore_index=True) if results else pd.DataFrame(columns=COLUMNS)
    return live, failures


def merge_data(backup, live):
    if live.empty:
        return backup.copy()
    return (pd.concat([backup, live], ignore_index=True)
            .drop_duplicates(["Country","Year","Indicator"], keep="last")
            .sort_values(["Country","Year","Indicator"]).reset_index(drop=True))


def wide(data, country="DZA", first=None, last=None):
    subset = data[data.Country == country]
    table = subset.pivot(index="Year", columns="Indicator", values="Value")
    if first is None:
        first = int(table.index.min()) if len(table) else 2000
    if last is None:
        last = int(table.index.max()) if len(table) else first
    return table.reindex(index=range(first,last+1), columns=list(INDICATORS)).rename_axis("Year")


def correlation(table, keys, minimum=3):
    corr = table[keys].corr(min_periods=minimum)
    avail = table[keys].notna().astype(int)
    counts = avail.T @ avail
    return corr, counts


def regression(table, predictor, outcome):
    pairs = table[[predictor, outcome]].dropna()
    if predictor == outcome or len(pairs) < 4 or pairs[predictor].nunique() < 2 or pairs[outcome].nunique() < 2:
        return pairs, None
    result = stats.linregress(pairs[predictor], pairs[outcome])
    fitted = result.intercept + result.slope * pairs[predictor]
    resid = pairs[outcome] - fitted
    t = stats.t.ppf(.975, len(pairs)-2)
    ss = float(np.sum(resid**2))
    diffs = resid.diff()[pairs.index.to_series().diff().eq(1)]
    dw = float(np.sum(diffs**2)/ss) if ss > 1e-20 and len(diffs)==len(pairs)-1 else None
    return pairs, dict(n=len(pairs), slope=result.slope, intercept=result.intercept,
                       r=result.rvalue, r2=result.rvalue**2, p=result.pvalue,
                       low=result.slope-t*result.stderr, high=result.slope+t*result.stderr,
                       fitted=fitted, residual=resid, dw=dw)
