"""Algeria Economic Monitor V3. Run with streamlit run app.py."""
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from economics import INDICATORS, COUNTRIES, snapshot, refresh, merge_data, wide, correlation, regression
import branding as b

ROOT = Path(__file__).resolve().parent
GREEN = "#087443"
INK = "#173C30"
CREAM = "#F7F6EF"

st.set_page_config(page_title="Algeria Economic Monitor", page_icon="🇩🇿", layout="wide")
st.markdown("""<style>
[data-testid="stMetric"]{background:#fff;border:1px solid #DAE4D8;border-top:3px solid #087443;padding:12px;border-radius:12px;}
[data-testid="stSidebar"]{border-right:1px solid #DAE4D8;}
h1,h2,h3{letter-spacing:-.025em;}
.aem-header{background:#123C30;color:#fff;border-radius:16px;padding:22px 25px;margin-bottom:20px;}
.aem-header h1{color:#fff;font-size:clamp(1.7rem,3.5vw,2.6rem);margin:0;padding:0;}
.aem-header p{margin:.4rem 0;color:#DCE9DB;}
.aem-header .aem-author{font-weight:600;color:#fff;margin-top:12px;}
</style>""", unsafe_allow_html=True)

lang = st.sidebar.radio("Language / Langue", ["English","Français"], horizontal=True, key="lang")
fr = lang == "Français"
def T(en, french):
    return french if fr else en
def label(key):
    return INDICATORS[key][2 if fr else 1]
def country(code):
    return COUNTRIES[code][1 if fr else 0]

pages = ["overview","comparison","analysis","data","method","about"]
titles = dict(zip(pages, [
    T("Economic overview","Vue économique"),T("International comparison","Comparaison internationale"),
    T("Statistical analysis","Analyse statistique"),T("Data & coverage","Données et couverture"),
    T("Methodology","Méthodologie"),T("About the author","À propos de l’auteur")]))
page = st.sidebar.radio(T("Explore","Explorer"), pages, format_func=titles.get, key="page")
st.sidebar.markdown("---")

@st.cache_data(ttl=86400, show_spinner=False)
def cached_refresh(countries, keys):
    data, failed = refresh(countries, keys)
    return data, failed, datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

def chart(fig, key):
    fig.update_layout(template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
                      font=dict(color=INK), margin=dict(l=10,r=12,b=15,t=30), legend_title_text="")
    fig.update_xaxes(gridcolor="#E5EBE4")
    fig.update_yaxes(gridcolor="#E5EBE4")
    st.plotly_chart(fig, use_container_width=True, theme=None, key=key)

def fmt(x, key, signed=False):
    if pd.isna(x):
        return "—"
    sign = "+" if signed and x > 0 else ""
    if key == "GDP_Billion_USD":
        return f"{sign}${x:,.2f}B" if not fr else f"{sign}{x:,.2f} Md $"
    if key == "GDP_Per_Capita":
        return f"{sign}${x:,.2f}"
    unit = T(" pp"," pt") if signed else "%"
    return f"{sign}{x:,.2f}{unit}"

st.markdown(f'<div class="aem-header"><h1>🇩🇿 {T("Algeria Economic Monitor","Observatoire économique de l’Algérie")}</h1>'
            f'<p>{T("Macroeconomic indicators · International comparisons · Statistical analysis","Indicateurs macroéconomiques · Comparaisons internationales · Analyse statistique")}</p>'
            f'<p class="aem-author">{T("Developed by","Conçu par")} {b.AUTHOR}</p>'
            f'<p>{T("Independent student project","Projet étudiant indépendant")} · École Supérieure d’Économie d’Oran</p></div>',
            unsafe_allow_html=True)

backup = snapshot(ROOT / "algeria_economy.csv")
if st.sidebar.button(T("Refresh World Bank data","Actualiser les données de la Banque mondiale")):
    cached_refresh.clear()
with st.spinner(T("Checking World Bank data…","Vérification des données de la Banque mondiale…")):
    live, failed, checked = cached_refresh(("DZA",), tuple(INDICATORS))
# Preserve any last successful API values in this session during an outage.
old = st.session_state.get("last_algeria", backup)
data = merge_data(merge_data(backup,old),live)
st.session_state["last_algeria"] = data
base = wide(data)
last = int(base.index.max())
first = int(base.index.min())
start,end = st.sidebar.slider(T("Year range","Période"),first,last,(first,last),key="period")
filtered = base.loc[start:end]
st.sidebar.caption(T("Last API check: ","Dernière vérification API : ")+checked)
if failed:
    st.sidebar.warning(T("Some API requests failed. Available saved data are retained.","Certaines requêtes API ont échoué. Les données enregistrées disponibles sont conservées."))
else:
    st.sidebar.caption(T("API requests completed. Unpublished years remain missing.","Requêtes API terminées. Les années non publiées restent manquantes."))
st.sidebar.caption(T("Source: World Bank WDI","Source : Banque mondiale, WDI"))
Y = T("Year","Année")

if page == "overview":
    st.subheader(T("Latest published observations","Dernières observations publiées"))
    keys = ["GDP_Billion_USD","GDP_Growth","Inflation","Unemployment"]
    for slot,key in zip(st.columns(4),keys):
        series = base[key].dropna()
        if series.empty:
            slot.metric(label(key),"—")
            continue
        year = int(series.index[-1])
        delta = series.iloc[-1] - series.iloc[-2] if len(series)>1 and series.index[-2]==year-1 else np.nan
        slot.metric(label(key),fmt(series.iloc[-1],key),delta=fmt(delta,key,True) if pd.notna(delta) else None,
                    delta_color="inverse" if key in ["Inflation","Unemployment"] else "normal")
        slot.caption(str(year)+T(" · vs previous year"," · vs année précédente") if pd.notna(delta) else str(year))
    st.caption(T("Headline values use the latest available year for each indicator, independently of the period filter.",
                 "Les valeurs clés utilisent la dernière année disponible pour chaque indicateur, indépendamment de la période choisie."))
    key = st.selectbox(T("Economic indicator","Indicateur économique"),list(INDICATORS),format_func=label,key="trend")
    s=filtered[key]
    if s.notna().any():
        fig=go.Figure(go.Scatter(x=s.index,y=s,mode="lines+markers",connectgaps=False,
                                 line=dict(color=GREEN,width=3),marker=dict(size=7),
                                 hovertemplate="%{x}: %{y:,.2f}<extra></extra>"))
        fig.update_layout(height=415,xaxis_title=Y,yaxis_title=label(key))
        fig.update_xaxes(tickformat="d",dtick=max(1,int(np.ceil((end-start)/6))))
        if key=="GDP_Growth": fig.add_hline(y=0,line_dash="dot",line_color="#9C5845")
        chart(fig,"trend_chart")
        a,c,d=st.columns(3)
        a.metric(T("Observations","Observations"),f"{s.count()} / {len(s)}")
        c.metric(T("Period average","Moyenne de la période"),fmt(s.mean(),key))
        d.metric(T("Period range","Étendue"),f"{fmt(s.min(),key)} – {fmt(s.max(),key)}")
    else:
        st.info(T("No observations for this indicator in the selected period.","Aucune observation pour cet indicateur sur la période sélectionnée."))
    if key in ["GDP_Billion_USD","GDP_Per_Capita"]:
        st.caption(T("Current-dollar amounts reflect both exchange rates and price changes.","Les montants en dollars courants reflètent aussi les variations des taux de change et des prix."))
    if key=="Oil_Rents":
        st.caption(T("Missing values are kept as gaps. Oil rents are not total hydrocarbon rents.","Les données manquantes ne sont pas imputées. Les rentes pétrolières ne représentent pas toutes les rentes d’hydrocarbures."))

elif page == "comparison":
    st.subheader(T("Compare Algeria internationally","Comparer l’Algérie à l’international"))
    selected = st.multiselect(T("Comparison economies (up to 5)","Économies de comparaison (5 maximum)"),
        [k for k in COUNTRIES if k!="DZA"],default=["MAR","TUN","FRA"],max_selections=5,format_func=country,key="countries")
    key = st.selectbox(T("Indicator","Indicateur"),list(INDICATORS),index=4,format_func=label,key="compare_key")
    codes = ("DZA",*selected)
    with st.spinner(T("Loading international data…","Chargement des données internationales…")):
        international, errors, timestamp = cached_refresh(codes,(key,)) if selected else (live[live.Indicator==key],[],checked)
    session_key="compare_"+key
    saved=st.session_state.get(session_key,data.iloc[0:0])
    joined=merge_data(merge_data(data,saved),international)
    st.session_state[session_key]=joined[joined.Indicator==key]
    tables=[]
    for code in codes:
        t=wide(joined,code,start,end)[key]
        tables.append(pd.DataFrame({Y:t.index,"Value":t.values,"Economy":country(code)}))
    frame=pd.concat(tables,ignore_index=True)
    missing=[country(code) for code,t in zip(codes,tables) if t.Value.notna().sum()==0]
    if errors or missing:
        st.warning(T("Some comparison data are unavailable. No values are invented.","Certaines données comparatives sont indisponibles. Aucune valeur n’est inventée.")+
            (" "+", ".join(missing) if missing else ""))
    if frame.Value.notna().any():
        mode=st.radio(T("Display","Affichage"),["level","index"],format_func=lambda v:T("Actual values","Valeurs réelles") if v=="level" else T("Index (common year = 100)","Indice (année commune = 100)"),horizontal=True,key="compare_mode",
            disabled=key not in ["GDP_Billion_USD","GDP_Per_Capita"])
        unit=label(key)
        if mode=="index" and key in ["GDP_Billion_USD","GDP_Per_Capita"]:
            p=frame.pivot(index=Y,columns="Economy",values="Value").dropna(axis=1,how="all")
            common=p.dropna()
            common=common[(common>0).all(axis=1)]
            if common.empty:
                st.warning(T("No shared positive base year. Showing actual values.","Aucune année de base positive commune. Affichage des valeurs réelles."))
            else:
                yr=int(common.index[0])
                frame["Value"]=frame.apply(lambda row: row.Value/common.loc[yr,row.Economy]*100 if row.Economy in common.columns else np.nan,axis=1)
                unit=T(f"Index ({yr} = 100)",f"Indice ({yr} = 100)")
        fig=px.line(frame,x=Y,y="Value",color="Economy",markers=True,
                    labels={"Value":unit,"Economy":T("Economy","Économie")},
                    color_discrete_map={country("DZA"):GREEN},
                    color_discrete_sequence=["#547D9B","#BA753D","#805C99","#AD5151","#227F85"])
        fig.update_traces(connectgaps=False)
        fig.update_xaxes(tickformat="d",dtick=max(1,int(np.ceil((end-start)/6))))
        fig.update_layout(height=445)
        chart(fig,"comparison_chart")
        st.dataframe(frame.pivot(index=Y,columns="Economy",values="Value").round(2),use_container_width=True)
        st.download_button(T("Download comparison CSV","Télécharger le CSV comparatif"),frame.to_csv(index=False).encode("utf-8"),"comparison.csv","text/csv")
    st.caption(T("API check: ","Vérification API : ")+timestamp)

elif page == "analysis":
    st.subheader(T("Correlation matrix","Matrice de corrélation"))
    keys=st.multiselect(T("Indicators","Indicateurs"),list(INDICATORS),
                        default=["GDP_Growth","Inflation","Unemployment","Oil_Rents"],format_func=label,key="matrix_keys")
    if len(keys)>=2:
        corr,counts=correlation(filtered,keys)
        names=[label(k) for k in keys]
        fig=go.Figure(go.Heatmap(z=corr.to_numpy(),x=names,y=names,zmin=-1,zmax=1,
            colorscale=[[0,"#B94049"],[.5,"#F7F6EF"],[1,GREEN]],customdata=counts.to_numpy(),
            text=np.where(corr.notna(),np.round(corr,2).astype(str),"—"),texttemplate="%{text}",
            hovertemplate="%{x}<br>%{y}<br>r=%{z:.2f}<br>n=%{customdata}<extra></extra>",
            colorbar=dict(title="r")))
        fig.update_layout(height=420)
        chart(fig,"corr_chart")
        st.caption(T("Pairwise complete observations. Each cell may use different years. At least three paired observations are required; constant series are undefined.",
                     "Observations complètes par paire. Les années peuvent varier selon les cellules. Trois observations appariées minimum ; séries constantes non définies."))
        with st.expander(T("Observation counts","Effectifs par paire")):
            st.dataframe(counts.rename(index=label,columns=label),use_container_width=True)
    else:
        st.info(T("Select at least two indicators.","Sélectionnez au moins deux indicateurs."))
    st.divider()
    st.subheader(T("Simple linear regression","Régression linéaire simple"))
    left,right=st.columns(2)
    x=left.selectbox(T("Explanatory variable X","Variable explicative X"),list(INDICATORS),index=5,format_func=label,key="reg_x")
    y=right.selectbox(T("Response variable Y","Variable expliquée Y"),[k for k in INDICATORS if k!=x],index=([k for k in INDICATORS if k!=x].index("GDP_Growth") if x!="GDP_Growth" else 0),format_func=label,key="reg_y")
    exclude=st.multiselect(T("Exclude years for sensitivity analysis","Exclure des années pour l’analyse de sensibilité"),filtered.index.tolist(),key="excluded")
    full_pairs, full=regression(filtered,x,y)
    pairs, model=regression(filtered.drop(index=exclude),x,y)
    if model is None:
        st.info(T("Regression needs at least four paired, non-constant observations.","La régression nécessite au moins quatre observations appariées non constantes."))
    else:
        c1,c2,c3,c4=st.columns(4)
        c1.metric("n",model["n"])
        c2.metric("R²",f'{model["r2"]:.3f}')
        c3.metric(T("Pearson r","r de Pearson"),f'{model["r"]:.3f}')
        c4.metric("p",f'{model["p"]:.4g}')
        plot=pairs.reset_index()
        fig=px.scatter(plot,x=x,y=y,hover_name="Year",labels={x:label(x),y:label(y)})
        fig.update_traces(marker=dict(color=GREEN,size=10))
        if 2020 in pairs.index:
            fig.add_scatter(x=[pairs.loc[2020,x]],y=[pairs.loc[2020,y]],mode="markers+text",text=["2020"],textposition="top center",name="2020",marker=dict(color="#BB573C",size=12))
        xx=np.array([pairs[x].min(),pairs[x].max()])
        fig.add_scatter(x=xx,y=model["intercept"]+model["slope"]*xx,mode="lines",name=T("OLS fit","Ajustement MCO"),line=dict(color="#C18A35",width=3))
        fig.update_layout(height=420)
        chart(fig,"reg_chart")
        st.write(T("Slope","Pente")+f' = {model["slope"]:.4g} · '+T("95% confidence interval","Intervalle de confiance à 95 %")+f' [{model["low"]:.4g}, {model["high"]:.4g}]')
        st.write(T("Two-sided test of zero slope (α = 5%)","Test bilatéral de pente nulle (α = 5 %)")+": "+
                (T("reject H₀ under classical assumptions","rejet de H₀ sous les hypothèses classiques") if model["p"]<.05 else T("fail to reject H₀ under classical assumptions","non-rejet de H₀ sous les hypothèses classiques")))
        if full is not None and exclude:
            st.caption(T("Before exclusions","Avant exclusions")+f': r = {full["r"]:.3f} (n={full["n"]}) → r = {model["r"]:.3f} (n={model["n"]})')
        if model["n"]<15: st.warning(T("Small sample. Estimates can be highly unstable.","Petit échantillon. Les estimations peuvent être très instables."))
        st.subheader(T("Residuals by year","Résidus par année"))
        fig=go.Figure(go.Scatter(x=pairs.index,y=model["residual"],mode="markers",marker=dict(color=GREEN,size=8)))
        fig.add_hline(y=0,line_dash="dash")
        fig.update_layout(height=290,xaxis_title=Y,yaxis_title=T("Residual","Résidu"))
        fig.update_xaxes(tickformat="d")
        chart(fig,"residual_chart")
        if model["dw"] is not None: st.caption(f'Durbin–Watson = {model["dw"]:.2f} · '+T("descriptive diagnostic, not a formal test","diagnostic descriptif, pas un test formel"))
        st.warning(T("Classical p-values and intervals assume independent, homoskedastic errors. Annual macroeconomic series can be autocorrelated or nonstationary. Results are exploratory and do not establish causation.",
                     "Les valeurs p et intervalles classiques supposent des erreurs indépendantes et homoscédastiques. Les séries macroéconomiques peuvent être autocorrélées ou non stationnaires. Les résultats sont exploratoires et ne démontrent pas de causalité."))

elif page == "data":
    st.subheader(T("Algeria: filtered data","Algérie : données filtrées"))
    st.dataframe(filtered.rename(columns=label).rename_axis(Y).round(2),use_container_width=True)
    st.download_button(T("Download CSV","Télécharger le CSV"),filtered.to_csv().encode("utf-8"),"algeria_filtered.csv","text/csv")
    st.subheader(T("Coverage by indicator","Couverture par indicateur"))
    coverage=[]
    for key in INDICATORS:
        s=filtered[key].dropna()
        coverage.append({T("Indicator","Indicateur"):label(key),T("Available","Disponibles"):len(s),T("Missing","Manquantes"):len(filtered)-len(s),
                         T("Latest in range","Dernière année"):int(s.index.max()) if len(s) else "—"})
    st.dataframe(pd.DataFrame(coverage),hide_index=True,use_container_width=True)
    st.subheader(T("Data provenance","Provenance des données"))
    source=data[data.Year.between(start,end)].copy()
    source.Source=source.Source.replace({"CSV":T("Bundled CSV","CSV intégré"),"WDI API":"WDI API"})
    source.Indicator=source.Indicator.map(label)
    source=source.rename(columns={"Year":Y,"Indicator":T("Indicator","Indicateur"),"Value":T("Value","Valeur"),"Source":"Source"}).drop(columns="Country")
    st.dataframe(source,use_container_width=True,hide_index=True)
    st.caption(T("The bundled Algeria extract covers 2000–2025. API observations supersede matching saved values. Missing API values do not erase saved observations. CSV-only values may be older revisions.","L’extrait algérien intégré couvre 2000–2025. Les observations API remplacent les valeurs enregistrées correspondantes. Les valeurs API manquantes ne les effacent pas ; le CSV peut contenir d’anciennes révisions."))

elif page == "method":
    st.subheader(T("Sources and methodology","Sources et méthodologie"))
    st.markdown(T("Annual World Development Indicators (WDI), World Bank, source ID 2. Select a series to open its official metadata.",
                 "Indicateurs du développement dans le monde (WDI), Banque mondiale, source 2. Consultez les métadonnées officielles des séries."))
    for key,(code,*_) in INDICATORS.items():
        st.markdown(f"[{label(key)}](https://data.worldbank.org/indicator/{code}) · `{code}`")
    st.markdown(T("#### Data cleaning and updates","#### Nettoyage et actualisation"))
    st.write(T("Years are aligned on a calendar-year basis. GDP is divided by one billion; percentage indicators retain their original scale. Null values and API forecasts flagged F are excluded from analysis. API retrieval is attempted on access with a 24-hour cache, plus manual refresh. New years appear when published observations are returned. No background jobs run when the app is asleep; no estimates are generated.",
               "Les années sont alignées sur l’année civile. Le PIB est divisé par un milliard ; les taux conservent leur échelle. Les valeurs nulles et les prévisions API signalées F sont exclues. L’API est interrogée à l’ouverture avec un cache de 24 heures et une actualisation manuelle. Les nouvelles années apparaissent lorsque des observations publiées sont disponibles. Aucun traitement en arrière-plan lorsque l’application est inactive ; aucune estimation n’est générée."))
    st.markdown(T("#### Pearson correlation","#### Corrélation de Pearson"))
    st.latex(r"r=\frac{\sum_i(x_i-\bar{x})(y_i-\bar{y})}{\sqrt{\sum_i(x_i-\bar{x})^2\sum_i(y_i-\bar{y})^2}}")
    st.write(T("The matrix uses pairwise complete years, so sample sizes differ. An index of 100 compares relative changes from a common positive base year.","La matrice utilise les années complètes par paire ; les effectifs varient. Un indice de base 100 compare les évolutions relatives à partir d’une année commune positive."))
    st.markdown(T("#### Ordinary least squares and hypothesis testing","#### Moindres carrés ordinaires et tests d’hypothèses"))
    st.latex(r"y_i=\beta_0+\beta_1x_i+\varepsilon_i")
    st.latex(r"\hat\beta_1=\frac{\sum_i(x_i-\bar{x})(y_i-\bar{y})}{\sum_i(x_i-\bar{x})^2}")
    st.latex(r"R^2=1-\frac{\sum_i(y_i-\hat{y}_i)^2}{\sum_i(y_i-\bar{y})^2},\quad t=\frac{\hat\beta_1}{SE(\hat\beta_1)}")
    st.write(T("The two-sided t-test uses n−2 degrees of freedom to evaluate a zero slope. A 95% interval uses the classical standard error. Excluding years lets visitors assess sensitivity. Results are descriptive: trends, confounding and serial dependence can invalidate classical inference. Tests are exploratory and unadjusted for multiple comparisons.",
               "Le test t bilatéral utilise n−2 degrés de liberté pour évaluer une pente nulle. L’intervalle à 95 % utilise l’erreur standard classique. L’exclusion d’années permet d’évaluer la sensibilité. Les tendances, facteurs de confusion et dépendances temporelles peuvent invalider l’inférence classique. Les tests sont exploratoires et non corrigés pour comparaisons multiples."))
    st.markdown("[World Bank API documentation](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581-api-basic-call-structures) · [SciPy linregress](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.linregress.html)")

else:
    st.subheader(T("About the author","À propos de l’auteur"))
    a,c=st.columns([1,3])
    with a:
        if (ROOT/b.AVATAR).is_file():
            st.image(str(ROOT/b.AVATAR),width=150)
        else:
            st.markdown('<div style="border-radius:50%;width:110px;height:110px;display:grid;place-items:center;background:#123C30;color:#F7D670;font-size:32px;font-weight:bold;">SY ⚡</div>',unsafe_allow_html=True)
    with c:
        st.markdown(f"### {b.AUTHOR}")
        st.write(T("Digital Economy & Data Analysis Student","Étudiant en économie numérique et analyse des données"))
        st.markdown(f"[École Supérieure d’Économie d’Oran]({b.SCHOOL_URL})")
        st.image(str(ROOT/b.SCHOOL_LOGO) if (ROOT/b.SCHOOL_LOGO).is_file() else b.SCHOOL_LOGO_URL,width=170)
        st.write(T("I created this independent project to explore Algeria’s economic evolution, compare macroeconomic indicators internationally and practice reproducible statistical analysis.",
                   "J’ai créé ce projet indépendant pour explorer l’évolution économique de l’Algérie, comparer des indicateurs macroéconomiques à l’international et pratiquer l’analyse statistique reproductible."))
        if b.LINKEDIN_URL: st.link_button("LinkedIn",b.LINKEDIN_URL)
        if b.GITHUB_URL: st.link_button("GitHub",b.GITHUB_URL)
    st.markdown(T("#### Skills demonstrated","#### Compétences mobilisées"))
    st.write(T("Python · Data cleaning · API integration · Interactive visualization · Descriptive statistics · Regression analysis · Streamlit",
               "Python · Nettoyage de données · Intégration API · Visualisation interactive · Statistiques descriptives · Régression · Streamlit"))
    st.caption(T("Independent student portfolio project. No institutional endorsement is claimed.","Projet de portfolio étudiant indépendant, sans revendication de soutien institutionnel."))

st.divider()
st.caption(f"© {datetime.now(timezone.utc).year} {b.AUTHOR} · {T('Independent student project · World Bank WDI','Projet étudiant indépendant · Banque mondiale WDI')}")
st.markdown(f"[LinkedIn]({b.LINKEDIN_URL}) · [GitHub]({b.GITHUB_URL})")
