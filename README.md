# Algeria Economic Monitor V3

Independent portfolio project by **Said Yousfi**, Digital Economy & Data Analysis Student, École Supérieure d’Économie d’Oran.

A bilingual Streamlit dashboard for annual World Development Indicators, with Algeria's historical data, international comparisons, correlation and exploratory simple linear regression.

## Deploy on your existing Streamlit dashboard

1. Extract this ZIP.
2. In the existing GitHub repository, upload `app.py`, `economics.py`, `branding.py`, `algeria_economy.csv`, `requirements.txt`, `README.md`, `test_economics.py`, and any included avatar asset. Preserve the existing notebook and any other project files. Replace files with matching names.
3. Create the path `.streamlit/config.toml` in the repository using the supplied contents (GitHub's **Add file → Create new file** accepts the full path). If your existing Git client can upload hidden directories, you can upload it directly instead.
4. Commit to the branch that Streamlit Cloud already deploys. Streamlit should pick up the changes; if not, reboot the app from its management interface. The app entry point remains `app.py`.
5. Open your public dashboard. Test both languages, compare countries, choose 2022–2025 to check the correlation matrix, exclude 2020 in regression, and confirm that the school image and your links display properly.

## Run in Google Colab or locally

Install the dependencies with `pip install -r requirements.txt`. Run `streamlit run app.py`. For automated data/statistical tests, run `python -m unittest -v test_economics`.

## Automatic updates

The app checks the World Bank WDI API when accessed, using a 24-hour cache and a manual refresh button. Each indicator is fetched independently in parallel to reduce the effect of API outages. The rolling end date is the server's current year, and the year filter expands when published observations arrive. API observations explicitly marked as forecasts are excluded. Missing values are not imputed. The bundled Algeria CSV (2000–2025) remains available when the API is unreachable; last successful observations are also retained in the current session. The app does not run unattended while Streamlit sleeps, and session data may be lost on reboot. International comparisons depend on API availability. API and CSV provenance is displayed separately.

## Branding

Edit `branding.py` if your public profile URLs change. The LinkedIn domain was corrected to linkedin.com from the supplied typo; verify the profile slug after deploying. The school logo uses the official image URL supplied by Said. If the remote graphic fails to load, upload an approved local `school_logo.png` to the repository root. The logo appears only in the author section. This project is independent and does not claim institutional endorsement. Confirm applicable school logo usage guidelines before publishing. The original lightning-themed avatar may optionally be replaced by an image you have permission to publish.

## Sources and limitations

- World Bank World Development Indicators (source ID 2). Indicator codes and definitions are linked in the methodology page.
- GDP and GDP per capita use current US dollars, so they reflect price and exchange-rate changes; GDP growth is real.
- Oil rents are not total hydrocarbon rents. The bundled oil-rent series currently ends in 2021.
- The correlation matrix uses pairwise complete observations; individual cells can have different sample sizes.
- The simple regression includes the classical two-sided slope test and 95% confidence interval. Temporal dependence, trends, heteroskedasticity and confounding can invalidate classical inference. Results are exploratory, unadjusted for multiple comparisons and do not establish causation.
- Tests cover the real bundled observations and a mocked World Bank API response containing an additional year, a forecast and missing values. The simulated 2026 observation appears only in tests and is not included in the dashboard dataset.
