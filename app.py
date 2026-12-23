"""Algeria Economic Monitor. Run with streamlit run app.py."""

from base64 import b64encode, b64decode
from datetime import datetime, timezone
from pathlib import Path
from http.client import HTTPException

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from economics import (
    COLUMNS,
    INDICATORS,
    COUNTRIES,
    snapshot,
    refresh,
    merge_data,
    wide,
    correlation,
    regression,
)
import branding as b

ROOT = Path(__file__).resolve().parent
GREEN, INK = "#007557", "#103d32"
PAGES = ["overview", "comparison", "analysis", "data", "method", "about"]
REPO = "https://github.com/saidraichu/algeria-economic-monitor"
OIL_SOURCE = "https://documents1.worldbank.org/curated/en/904101468295545451/pdf/956970NWP00PUB0B0WB0RER0No0330FINAL.pdf#page=14"
COVID_SOURCE = "https://www.who.int/news-room/speeches/item/who-director-general-s-opening-remarks-at-the-media-briefing-on-covid-19---11-march-2020"
st.set_page_config(
    page_title="Algeria Economic Monitor",
    page_icon="🇩🇿",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.html("""<style>
[data-testid="stMainBlockContainer"]{max-width:1280px;padding:4rem clamp(1rem,4vw,4rem) 3rem}
[data-testid="stMain"] [data-testid="stVerticalBlock"]{gap:.85rem}
[data-testid="stMetric"]{background:white;color:#113a30;border:1px solid #d9e5db;border-radius:14px;padding:14px}
[data-testid="stMetricValue"]{font-size:clamp(1.3rem,2.3vw,1.95rem)}
[data-testid="stPlotlyChart"]{border:1px solid #dce5dc;border-radius:15px;overflow:hidden;background:white}
[data-testid="stMain"] h3{letter-spacing:-.03em;font-size:1.35rem;padding-top:.5rem}
[data-testid="stMain"] a{color:#04735a}
[data-testid=stMarkdownContainer],.mini-grid,.aem-row,[data-testid=stMetric]{touch-action:pan-y pinch-zoom}
.mini-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;font-family:inherit}
.mini-card{background:#fff;color:#123e34;border:1px solid #dbe5df;border-radius:16px;padding:17px 19px 12px;overflow:hidden;box-shadow:0 3px 8px #16392804}
.mini-card .name{display:flex;justify-content:space-between;gap:4px;flex-wrap:wrap;align-items:baseline;font-size:14px;font-weight:600}
.mini-card .date{font-size:12px;color:#61766b;font-weight:400}
.mini-card .figure{font:600 clamp(25px,2.5vw,35px)/1.3 Arial,sans-serif;letter-spacing:-.055em;margin:5px 0}
.mini-card .delta{font-size:13px;line-height:1.3;color:#486456;font-variant-numeric:tabular-nums}
.mini-card img{display:block;width:100%;height:38px;margin-top:11px}
.aem-row{display:flex;align-items:baseline;justify-content:space-between;gap:8px;flex-wrap:wrap;color:inherit}
.aem-row strong{font-size:1.15rem;letter-spacing:-.025em}
.aem-row small{font-size:.83rem;opacity:.8}
.aem-note{font-size:14px;line-height:1.6;border-left:3px solid #009366;padding:6px 14px}
@media(max-width:860px){.mini-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}
.mini-card{padding:12px}.mini-card .name{font-size:13px}.mini-card .delta{font-size:12px}
.mini-card img{height:29px;margin-top:8px}.mini-card .figure{font-size:clamp(19px,5vw,27px)}
[data-testid="stMainBlockContainer"]{padding:3.8rem 1rem 2rem}}
</style>""")

# Use a native Streamlit component to send only deliberate page changes to Python.
# The local carousel handles its own gestures, without a network round trip.
NAV_CSS = """
*{box-sizing:border-box}button,select{font:inherit;cursor:pointer;border:none;background:none;color:inherit}
button:focus-visible,select:focus-visible{outline:3px solid #d69935;outline-offset:-3px}
.shell{touch-action:pan-y pinch-zoom;font-family:inherit;color:#143b32;container-type:inline-size}
.head{display:flex;align-items:center;gap:16px;padding:7px 0 18px}
.brand{display:flex;align-items:end;gap:4px;justify-content:center;flex-shrink:0;background:#063f33;border-radius:15px;
width:60px;height:60px;padding:14px 10px;transform:rotate(-2deg)}
.brand i{display:block;width:8px;border-radius:1px;background:#a8e4be;transform:skew(-12deg);height:40%}
.brand i:nth-child(2){height:68%;background:white}.brand i:last-child{height:100%;background:#e5b968}
h1{margin:0;letter-spacing:-.045em;font:normal 700 clamp(22px,3.4cqw,41px)/1.1 Georgia,serif;letter-spacing:-.045em}
.by{font:14px/1.4 Arial,sans-serif;color:#49665b;margin-top:5px}
.lang{display:flex;margin-left:auto;align-self:center;background:#e3ebe3;border-radius:10px;padding:3px;font:bold 13px Arial,sans-serif}
.lang button{padding:9px 12px;border-radius:8px}.lang button[aria-pressed=true]{background:#fff;box-shadow:0 1px 3px #1233}
nav{display:flex;gap:6px;border-block:1px solid #d4ded6;align-items:center;font:600 14px Arial,sans-serif;padding:7px 0}
nav button{padding:11px clamp(9px,1.55cqw,23px);border-radius:9px}
nav button:hover{background:#e4ebe4}nav button[aria-current=page]{background:#0a5944;color:white}
.mobile{display:none}
@container(max-width:850px){.head{gap:9px;padding-bottom:13px}.brand{display:none}.by{font-size:12px}
.lang{align-self:flex-start}.lang button{padding:8px;font-size:12px}
nav{display:none}.mobile{display:flex;align-items:center;gap:8px;padding:5px 0;border-block:1px solid #d4ded6}
.mobile button{font-size:22px;background:#0a5944;color:white;width:42px;height:40px;border-radius:9px}
.mobile button:disabled{background:#dde6df;color:#799689;cursor:default}
.mobile select{min-width:0;flex:1;font:600 15px Arial,sans-serif;padding:8px;text-align:center}
.mobile span{color:#536e63;font:12px Arial,sans-serif}
.hint{font:12px Arial,sans-serif;display:block;text-align:center;color:#526d61;margin-top:6px}}
@container(min-width:851px){.hint{display:none}}
"""
NAV_JS = r"""
export default function({parentElement:root, data:d, setTriggerValue:trigger}){
  const shell=root.querySelector('.shell');
  const page=d.page, names=d.names;
  let pending=false;
  const go=i=>{
    if(pending || i<0 || i>=names.length || i===page) return;
    pending=true; trigger('move',i);
  };
  shell.querySelector('h1').textContent=d.title;
  shell.querySelector('.by').textContent=d.by;
  const langs=shell.querySelectorAll('.lang button');
  langs.forEach((btn,i)=>{
    btn.setAttribute('aria-pressed',String(i===d.language));
    btn.onclick=()=>{if(i!==d.language)trigger('language',i)};
  });
  const nav=shell.querySelector('nav'), select=shell.querySelector('select');
  nav.replaceChildren(); select.replaceChildren();
  select.setAttribute('aria-label',d.menu);
  names.forEach((name,i)=>{
    let button=document.createElement('button');button.textContent=name;
    if(i===page)button.setAttribute('aria-current','page');
    button.onclick=()=>go(i);nav.append(button);
    select.add(new Option(name,i,false,i===page));
  });
  select.onchange=()=>go(Number(select.value));
  shell.querySelector('.mobile span').textContent=(page+1)+' / '+names.length;
  shell.querySelector('.hint').textContent=d.hint;
  shell.querySelectorAll('.mobile button').forEach((btn,i)=>{
    const to=page+(i?1:-1);btn.disabled=to<0||to>=names.length;
    btn.setAttribute('aria-label',d.arrows[i]);btn.onclick=()=>go(to);
  });
  const main=shell.closest('[data-testid="stMain"]') || document.querySelector('[data-testid="stMain"]');
  if(!main)return;
  if(main.dataset.aemPage!==String(page)){
    if(main.dataset.aemPage!==undefined)main.scrollTo({top:0,behavior:'instant'});
    main.dataset.aemPage=String(page);
  }
  let start=null;
  function begin(e){
    start=null;
    if(e.touches.length!==1)return;
    const t=e.touches[0];
    if(t.clientX<24 || t.clientX>window.innerWidth-24)return;
    const blocked='button,input,select,textarea,a,summary,[contenteditable=true],[role=slider],[role=combobox],.js-plotly-plot,[data-testid=stPlotlyChart],[data-testid=stDataFrame],[data-testid=stSlider],[data-testid=stMultiSelect],[data-testid=stSelectbox],.findings,canvas,iframe';
    if(e.composedPath().some(n=>n.matches?.(blocked)))return;
    start=[t.clientX,t.clientY,performance.now()];
  }
  function cancel(){start=null}
  function end(e){
    const a=start; start=null;
    if(!a || e.touches.length || performance.now()-a[2]>2100)return;
    const t=e.changedTouches[0],dx=t.clientX-a[0],dy=t.clientY-a[1];
    if(Math.abs(dx)>Math.max(58,Math.abs(dy)*1.8))go(page+(dx<0?1:-1));
  }
  const listeners={touchstart:begin,touchend:end,touchcancel:cancel};
  for(let [name,fn] of Object.entries(listeners))main.addEventListener(name,fn,{passive:true,capture:true});
  return ()=>{for(let [name,fn] of Object.entries(listeners))main.removeEventListener(name,fn,true)};
}
"""
NAV_HTML = """
<div class="shell"><div class="head"><div class="brand" aria-hidden="true"><i></i><i></i><i></i></div>
<div><h1></h1><div class="by"></div></div>
<div class="lang"><button aria-label="English">EN</button><button aria-label="Français">FR</button></div></div>
<nav></nav><div class="mobile"><button>‹</button><select></select><span></span><button>›</button></div>
<div class="hint"></div></div>
"""
FIND_CSS = """
*{box-sizing:border-box}
.findings{position:relative;overflow:hidden;background:linear-gradient(112deg,#063b31,#075842);color:white;
padding:20px 25px;border-radius:16px;container-type:inline-size;touch-action:pan-y pinch-zoom}
.top{display:flex;align-items:center;gap:10px;color:#e5f3ed;font:600 12px Arial,sans-serif;letter-spacing:.09em;text-transform:uppercase}
.top b{font-weight:600;color:#f5d18a}.count{margin-left:auto;font-variant-numeric:tabular-nums}
button{font:24px/1 Arial,sans-serif;border-radius:50%;border:1px solid #ffffff60;color:white;background:#ffffff08;width:36px;height:36px;cursor:pointer;padding-bottom:5px}
button:hover{background:#ffffff23}button:focus-visible{outline:2px solid gold}
h2{font:600 clamp(20px,2.4cqw,27px)/1.18 Georgia,serif;letter-spacing:-.023em;margin:2px 0 6px}
p{font:15px/1.5 Arial,sans-serif;color:#e0eee7;margin:0;max-width:85ch}
article{margin-top:5px}
@container(max-width:560px){.top{font-size:11px;letter-spacing:.04em;gap:7px}.top b{display:none}
p{font-size:14px}article{margin-top:9px}}
@media(max-width:680px){.findings{padding:14px 16px}}
@media(prefers-reduced-motion:no-preference){article.reveal{animation:reveal .19s ease-out}@keyframes reveal{from{opacity:.35;transform:translateY(4px)}to{opacity:1;transform:none}}}
"""
FIND_JS = """
export default function({parentElement:root,data:d}){
 const deck=root.querySelector('.findings'), story=deck.querySelector('article'), n=d.cards.length;
 let i=deck.dataset.period===d.period ? Number(deck.dataset.index || 0)%n : 0;
 deck.dataset.period=d.period;
 deck.setAttribute('aria-label',d.title);
 deck.querySelector('.top span').textContent=d.title;
 deck.querySelector('b').textContent=d.period;
 function show(next){
   i=(next+n)%n;deck.dataset.index=i;
   story.querySelector('h2').textContent=d.cards[i][0];
   story.querySelector('p').textContent=d.cards[i][1];
   deck.querySelector('.count').textContent=(i+1)+' / '+n;
   story.classList.remove('reveal');void story.offsetWidth;story.classList.add('reveal');
 }
 deck.querySelectorAll('button').forEach((btn,j)=>{
   btn.hidden=n===1;btn.setAttribute('aria-label',d.arrows[j]);btn.onclick=()=>show(i+(j?1:-1));
 });
 deck.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();show(i+(e.key==='ArrowLeft'?-1:1))}};
 let initial=null;
 deck.ontouchstart=e=>{initial=e.touches.length===1?e.touches[0]:null};
 deck.ontouchcancel=()=>initial=null;
 deck.ontouchend=e=>{
   if(!initial)return;
   const dx=e.changedTouches[0].clientX-initial.clientX,dy=e.changedTouches[0].clientY-initial.clientY;
   initial=null;if(Math.abs(dx)>Math.max(38,1.6*Math.abs(dy)))show(i+(dx<0?1:-1));
 };
 show(i);
}
"""
FIND_HTML = """<section tabindex="0" class="findings"><div class="top"><span></span><b></b>
<div class="count"></div><button>‹</button><button>›</button></div>
<article aria-live="polite" aria-atomic="true"><h2></h2><p></p></article></section>"""

state = st.session_state
state.setdefault("section", 0)
state.setdefault("language", 0)
language = state.language


def T(en, french):
    return french if language else en


def label(key):
    return INDICATORS[key][1 + language]


def country(code):
    return COUNTRIES[code][language]


def change_page():
    value = state["navigation"].get("move")
    if isinstance(value, int) and 0 <= value < len(PAGES):
        state.section = value


def change_language():
    value = state["navigation"].get("language")
    if value in (0, 1):
        state.language = value


names = T(
    ["Overview", "Compare", "Analysis", "Data", "Methodology", "About"],
    ["Vue d’ensemble", "Comparer", "Analyse", "Données", "Méthodologie", "Auteur"],
)
title = T("Algeria Economic Monitor", "Observatoire économique de l’Algérie")
by = f"{b.AUTHOR}  ·  École Supérieure d’Économie d’Oran"
v2 = getattr(st.components, "v2", None)
WIDTH = {"width": "stretch"} if v2 else {"use_container_width": True}
if v2:
    navbar = v2.component("aem_navigation", html=NAV_HTML, css=NAV_CSS, js=NAV_JS)
    navbar(
        key="navigation",
        data=dict(
            page=state.section,
            language=state.language,
            names=names,
            title=title,
            by=by,
            menu=T("Choose a page", "Choisir une page"),
            hint=T("Swipe left or right to change pages", "Balayez pour changer de page"),
            arrows=T(["Previous page", "Next page"], ["Page précédente", "Page suivante"]),
        ),
        on_move_change=change_page,
        on_language_change=change_language,
    )
else:
    # Older Streamlit releases still have full click/tap navigation.
    language = state.language = ["English", "Français"].index(
        st.radio("Language / Langue", ["English", "Français"], horizontal=True)
    )
    st.title(T("Algeria Economic Monitor", "Observatoire économique de l’Algérie"))
    st.caption(by)
    state.section = st.selectbox("Page", range(6), format_func=names.__getitem__)
page = PAGES[state.section]
fr = bool(state.language)
Y = T("Year", "Année")


@st.cache_data(ttl=86400, show_spinner=False, max_entries=96)
def cached_refresh(countries, keys):
    try:
        values, failures = refresh(countries, keys)
    except (OSError, ValueError, HTTPException):
        values, failures = pd.DataFrame(columns=COLUMNS), list(keys)
    return values, failures, datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def chart(fig, key):
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color=INK, family="Arial, sans-serif", size=12),
        margin=dict(l=14, r=22, b=14, t=45 if key in ("trend_chart", "comparison_chart") else 22),
        legend=dict(orientation="h", x=0, y=-0.24),
        legend_title_text="",
        dragmode=False,
        hoverlabel=dict(bgcolor=INK, font_color="white"),
    )
    fig.update_xaxes(gridcolor="#eaf0eb", automargin=True)
    fig.update_yaxes(gridcolor="#e1ebe4", automargin=True)
    st.plotly_chart(
        fig,
        **WIDTH,
        theme=None,
        key=key,
        config={
            "scrollZoom": False,
            "displaylogo": False,
            "displayModeBar": "hover",
            "responsive": True,
        },
    )


def num(x, places=2):
    value = f"{x:,.{places}f}"
    return value.replace(",", " ").replace(".", ",") if fr else value


def fmt(x, key, signed=False):
    if pd.isna(x):
        return "—"
    sign = "+" if x > 0 and signed else "−" if x < 0 else ""
    v = num(abs(x))
    if key == "GDP_Billion_USD":
        return sign + T(f"${v}B", f"{v} Md $")
    if key == "GDP_Per_Capita":
        return sign + T(f"${v}", f"{v} $")
    return sign + v + (T(" pp", " pt") if signed else T("%", " %"))


def events(fig, lo, hi):
    for year, en, french in [
        (2014, "Oil price drop", "Chute du pétrole"),
        (2020, "COVID-19", "COVID-19"),
    ]:
        if lo <= year <= hi and lo < hi:
            fig.add_vline(x=year, line_dash="dot", line_color="#ad8450", line_width=1.4, layer="below")
            fig.add_annotation(
                x=year,
                yref="paper",
                y=1.02,
                yanchor="bottom",
                xanchor="right" if year >= lo + (hi - lo) * 0.5 else "left",
                yshift=15 if year == 2020 and lo <= 2014 else 0,
                text=T(en, french),
                font=dict(color="#815122", size=11),
                showarrow=False,
            )


def spark(series, ink):
    """A gap in the source leaves a gap in the miniature chart."""
    values = series.dropna()
    if values.empty:
        return ""
    low = values.min()
    scale = max(values.max() - low, 1e-12)
    segments = []
    dots = []
    for year, value in series.items():
        if pd.isna(value):
            segments.append("")
            continue
        x = 4 + 192 * (year - series.index[0]) / max(1, len(series) - 1)
        y = 34 - 29 * (value - low) / scale
        if not segments or not segments[-1]:
            segments.append(f"M{x:.1f} {y:.1f}")
            dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.8"/>')
        else:
            segments[-1] += f" L{x:.1f} {y:.1f}"
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 39" preserveAspectRatio="none" aria-hidden="true" fill="{ink}">'
        f'<path d="{" ".join(segments)}" fill="none" stroke="{ink}" stroke-linejoin="round" stroke-width="2.3"/>'
        f'{"".join(dots)}<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2"/></svg>'
    )

    encoded = b64encode(svg.encode()).decode()
    return f'<img draggable="false" alt="" src="data:image/svg+xml;base64,{encoded}">'


def cards(table):
    tiles = []
    for key, name, ink in [
        ("GDP_Billion_USD", T("GDP · US$", "PIB · $ US"), GREEN),
        ("GDP_Growth", T("Real growth", "Croissance réelle"), "#107684"),
        ("Inflation", "Inflation", "#b36b14"),
        ("Unemployment", T("Unemployment", "Chômage"), "#5765a0"),
    ]:
        s = table[key].dropna()
        dt = "—"
        delta = T("No comparison", "Sans comparaison")
        value = "—"
        if len(s):
            dt = str(s.index[-1])
            value = fmt(s.iloc[-1], key)
            if len(s) > 1 and s.index[-2] == s.index[-1] - 1:
                delta = fmt(s.iloc[-1] - s.iloc[-2], key, True) + T(" vs ", " vs ") + str(s.index[-2])
        tiles.append(
            f'<div class="mini-card"><div class="name">{name}<span class="date">{dt}</span></div>'
            f'<div class="figure">{value}</div><div class="delta">{delta}</div>{spark(table[key],ink)}</div>'
        )
    st.html('<div class="mini-grid">' + "".join(tiles) + "</div>")


def findings(table):
    """Every claim is recalculated from the observations in the selected interval."""
    result = []
    p = table[["Oil_Rents", "GDP_Growth"]].dropna()
    if len(p) >= 5 and 2020 in p.index and p.drop(index=2020).nunique().min() > 1:
        q = p.drop(index=2020)
        r = p.Oil_Rents.corr(p.GDP_Growth)
        r0 = q.Oil_Rents.corr(q.GDP_Growth)
        if np.isfinite([r, r0]).all():
            result.append(
                [
                    T("How much does 2020 change the picture?", "Quel poids a l’année 2020 ?"),
                    T(
                        f"For the {len(p)} years with both series ({p.index.min()}–{p.index.max()}), the correlation between oil rents (% of GDP) and real GDP growth is {num(r)}. Excluding 2020, it is {num(r0)}. The correlation alone cannot establish causation.",
                        f"Sur {len(p)} années ({p.index.min()}–{p.index.max()}), la corrélation entre les rentes pétrolières (% du PIB) et la croissance réelle du PIB est de {num(r)}. Sans 2020, elle est de {num(r0)}. Cette association ne prouve pas un lien causal.",
                    ),
                ]
            )
    prices = table.Inflation.dropna()
    if len(prices) >= 2:
        peak = prices.idxmax()
        yr = prices.index[-1]
        if peak != yr:
            difference = num(prices.max() - prices.iloc[-1])
            result.append(
                [
                    T(f"Inflation peaked in {peak}", f"Pic d’inflation en {peak}"),
                    T(
                        f"Annual inflation went from {fmt(prices.max(),'Inflation')} in {peak} to {fmt(prices.iloc[-1],'Inflation')} in {yr}, a decline of {difference} percentage points.",
                        f"Le taux d’inflation annuel est passé de {fmt(prices.max(),'Inflation')} en {peak} à {fmt(prices.iloc[-1],'Inflation')} en {yr}, soit une baisse de {difference} points de pourcentage.",
                    ),
                ]
            )
    g = table.GDP_Growth.dropna()
    if len(g) >= 2:
        result.append(
            [
                T("The range of real GDP growth", "Les écarts de croissance réelle"),
                T(
                    f"Annual real GDP growth averaged {fmt(g.mean(),'GDP_Growth')} over {len(g)} observations. It ranged from {fmt(g.min(),'GDP_Growth')} in {g.idxmin()} to {fmt(g.max(),'GDP_Growth')} in {g.idxmax()}.",
                    f"La croissance annuelle moyenne est de {fmt(g.mean(),'GDP_Growth')} sur {len(g)} observations. Elle varie de {fmt(g.min(),'GDP_Growth')} en {g.idxmin()} à {fmt(g.max(),'GDP_Growth')} en {g.idxmax()}.",
                ),
            ]
        )
    u = table.Unemployment.dropna()
    if len(u) >= 2:
        result.append(
            [
                T("Unemployment over the period", "Le chômage sur la période"),
                T(
                    f"The modeled unemployment rate was {fmt(u.iloc[0],'Unemployment')} in {u.index[0]} and {fmt(u.iloc[-1],'Unemployment')} in {u.index[-1]}. The lowest rate in this selection was {fmt(u.min(),'Unemployment')} in {u.idxmin()}.",
                    f"Le taux de chômage modélisé était de {fmt(u.iloc[0],'Unemployment')} en {u.index[0]} et de {fmt(u.iloc[-1],'Unemployment')} en {u.index[-1]}. Le minimum sur la période était de {fmt(u.min(),'Unemployment')} en {u.idxmin()}.",
                ),
            ]
        )
    return result


def show_findings(table, period):
    items = findings(table)
    if not items:
        st.caption(
            T(
                "Select at least two years to compare observations.",
                "Choisissez au moins deux années à comparer.",
            )
        )
        return
    heading = T("Key findings", "Résultats clés")
    if v2:
        deck = v2.component("aem_findings", html=FIND_HTML, css=FIND_CSS, js=FIND_JS)
        deck(
            key="findings_deck",
            data=dict(
                cards=items,
                title=heading,
                period=period,
                arrows=T(
                    ["Previous finding", "Next finding"], ["Résultat précédent", "Résultat suivant"]
                ),
            ),
        )
    else:
        with st.expander(heading, expanded=True):
            for title, body in items:
                st.write("**" + title + "**")
                st.write(body)


backup = snapshot(ROOT / "algeria_economy.csv")
data = state.get("last_algeria", backup)
if page in PAGES[:4]:
    with st.spinner(T("Checking World Bank data…", "Vérification des données de la Banque mondiale…")):
        live, failed, checked = cached_refresh(("DZA",), tuple(INDICATORS))
    data = merge_data(data, live)
    state["last_algeria"] = data
    base = wide(data)
    first, last = int(base.index.min()), int(base.index.max())
    if "period" not in state:
        state.period = state.get("years", (first, last))
    if last > state.get("previous_last", last) and state.period[1] == state.previous_last:
        state.period = (state.period[0], last)
    state.previous_last = last
    initial = state.period
    with st.expander(
        T("Period & sources", "Période et sources") + "  ·  " + f"{initial[0]}–{initial[1]}"
    ):
        start, end = st.slider(T("Year range", "Période"), first, last, key="period")
        st.caption(T("World Bank WDI · Checked ", "Banque mondiale WDI · Vérification ") + checked)
        if st.button(T("Refresh data", "Actualiser"), key="refresh"):
            cached_refresh.clear()
            st.rerun()
    state.years = (start, end)
    filtered = base.loc[start:end]
    period = f"{start}–{end}" if start != end else str(start)
    if failed or live.empty:
        st.caption(
            T(
                "Some World Bank series could not be refreshed. Saved data remain available.",
                "Certaines séries n’ont pas pu être actualisées. Les données enregistrées restent accessibles.",
            )
        )
    Y = T("Year", "Année")

if page == "overview":
    st.html(
        f'<div class="aem-row"><strong>{T("Economic overview","Vue économique")}</strong><small>{T("Latest in range","Dernières valeurs")} · {period}</small></div>'
    )
    cards(filtered)
    show_findings(filtered, period)
    with st.container(border=True):
        key = st.selectbox(
            T("Explore a trend", "Explorer une série"), list(INDICATORS), format_func=label, key="trend"
        )
        s = filtered[key]
        samples = s.dropna()
        if samples.empty:
            st.info(
                T(
                    "No published values for this selection.",
                    "Aucune valeur publiée pour cette sélection.",
                )
            )
        else:
            fig = go.Figure(
                go.Scatter(
                    x=s.index,
                    y=s,
                    mode="lines+markers",
                    connectgaps=False,
                    line=dict(color=GREEN, width=3),
                    marker=dict(size=6, color=GREEN, line=dict(color="white", width=1)),
                    hovertemplate="<b>%{x}</b> · %{y:,.2f}<extra></extra>",
                )
            )
            fig.update_layout(height=340, hovermode="x unified")
            fig.update_xaxes(
                tickformat="d",
                tick0=start,
                dtick=max(1, int(np.ceil((end - start) / 5))),
                range=[start - 0.25, end + 0.25],
                showgrid=False,
            )
            fig.update_yaxes(
                tickprefix="$" if key.startswith("GDP_") and key != "GDP_Growth" else "",
                ticksuffix="B" if key == "GDP_Billion_USD" else "" if key == "GDP_Per_Capita" else "%",
                zeroline=True,
                zerolinecolor="#93ad9f",
            )
            events(fig, start, end)
            chart(fig, "trend_chart")
            st.html(
                f'<div class="aem-row"><small>{T("Average","Moyenne")} <b>{fmt(samples.mean(),key)}</b> · {T("Range","Étendue")} <b>{fmt(samples.min(),key)} – {fmt(samples.max(),key)}</b></small><small>{samples.size}/{len(s)} {T("observations","observations")}</small></div>'
            )
        if key in ("GDP_Billion_USD", "GDP_Per_Capita"):
            st.caption(
                T(
                    "Current US dollars reflect changes in prices and exchange rates.",
                    "Les dollars courants reflètent les variations des prix et des taux de change.",
                )
            )
        if key == "Oil_Rents" and base[key].notna().any():
            st.caption(
                T("Latest oil rents observation", "Dernière observation des rentes pétrolières")
                + f" · {base[key].last_valid_index()}"
            )
    st.caption(
        T(
            "Annual World Bank data. Changes in rates are in percentage points (pp). Event markers provide historical context only.",
            "Données annuelles de la Banque mondiale. Les écarts de taux sont en points de pourcentage. Les repères historiques donnent du contexte.",
        )
    )
elif page == "comparison":
    st.subheader(T("Compare Algeria internationally", "Comparer l’Algérie à l’international"))
    selected = st.multiselect(
        T("Comparison economies (up to 5)", "Économies de comparaison (5 maximum)"),
        [k for k in COUNTRIES if k != "DZA"],
        default=["MAR", "TUN", "FRA"],
        max_selections=5,
        format_func=country,
        key="countries",
    )
    key = st.selectbox(
        T("Indicator", "Indicateur"), list(INDICATORS), index=4, format_func=label, key="compare_key"
    )
    codes = ("DZA", *selected)
    with st.spinner(T("Loading international data…", "Chargement des données internationales…")):
        international, errors, timestamp = (
            cached_refresh(codes, (key,)) if selected else (live[live.Indicator == key], [], checked)
        )
    session_key = "compare_" + key
    saved = st.session_state.get(session_key, data.iloc[0:0])
    joined = merge_data(merge_data(saved, data), international)
    st.session_state[session_key] = joined[joined.Indicator == key]
    tables = []
    for code in codes:
        t = wide(joined, code, start, end)[key]
        tables.append(pd.DataFrame({Y: t.index, "Value": t.values, "Economy": country(code)}))
    frame = pd.concat(tables, ignore_index=True)
    missing = [country(code) for code, t in zip(codes, tables) if t.Value.notna().sum() == 0]
    if errors or missing:
        st.warning(
            T(
                "Some comparison data are unavailable. No values are invented.",
                "Certaines données comparatives sont indisponibles. Aucune valeur n’est inventée.",
            )
            + (" " + ", ".join(missing) if missing else "")
        )
    if frame.Value.notna().any():
        mode = st.radio(
            T("Display", "Affichage"),
            ["level", "index"],
            format_func=lambda v: (
                T("Actual values", "Valeurs réelles")
                if v == "level"
                else T("Index (common year = 100)", "Indice (année commune = 100)")
            ),
            horizontal=True,
            key="compare_mode_" + ("money" if key in ["GDP_Billion_USD", "GDP_Per_Capita"] else "rate"),
            disabled=key not in ["GDP_Billion_USD", "GDP_Per_Capita"],
        )
        unit = label(key)
        if mode == "index" and key in ["GDP_Billion_USD", "GDP_Per_Capita"]:
            p = frame.pivot(index=Y, columns="Economy", values="Value").dropna(axis=1, how="all")
            common = p.dropna()
            common = common[(common > 0).all(axis=1)]
            if common.empty:
                st.warning(
                    T(
                        "No shared positive base year. Showing actual values.",
                        "Aucune année de base positive commune. Affichage des valeurs réelles.",
                    )
                )
            else:
                yr = int(common.index[0])
                frame["Value"] = frame.apply(
                    lambda row: (
                        row.Value / common.loc[yr, row.Economy] * 100
                        if row.Economy in common.columns
                        else np.nan
                    ),
                    axis=1,
                )
                unit = T(f"Index ({yr} = 100)", f"Indice ({yr} = 100)")
        fig = px.line(
            frame,
            x=Y,
            y="Value",
            color="Economy",
            markers=True,
            labels={"Value": unit, "Economy": T("Economy", "Économie")},
            color_discrete_map={country("DZA"): GREEN},
            color_discrete_sequence=["#547D9B", "#BA753D", "#805C99", "#AD5151", "#227F85"],
        )
        fig.update_traces(connectgaps=False)
        fig.update_xaxes(tickformat="d", tick0=start, dtick=max(1, int(np.ceil((end - start) / 5))))
        fig.update_layout(height=445)
        events(fig, start, end)
        chart(fig, "comparison_chart")
        st.dataframe(frame.pivot(index=Y, columns="Economy", values="Value").round(2), **WIDTH)
        st.download_button(
            T("Download comparison CSV", "Télécharger le CSV comparatif"),
            frame.to_csv(index=False).encode("utf-8"),
            "comparison.csv",
            "text/csv",
        )
    st.caption(T("API check: ", "Vérification API : ") + timestamp)

elif page == "analysis":
    st.subheader(T("Correlation matrix", "Matrice de corrélation"))
    keys = st.multiselect(
        T("Indicators", "Indicateurs"),
        list(INDICATORS),
        default=["GDP_Growth", "Inflation", "Unemployment", "Oil_Rents"],
        format_func=label,
        key="matrix_keys",
    )
    if len(keys) >= 2:
        corr, counts = correlation(filtered, keys)
        short = T(
            ["GDP", "Growth", "CPI", "Unemp.", "GDP/cap.", "Oil"],
            ["PIB", "Croiss.", "IPC", "Chôm.", "PIB/hab.", "Pétrole"],
        )
        aliases = dict(zip(INDICATORS, short))
        names = [aliases[k] for k in keys]
        fig = go.Figure(
            go.Heatmap(
                z=corr.to_numpy(),
                x=names,
                y=names,
                zmin=-1,
                zmax=1,
                colorscale=[[0, "#B94049"], [0.5, "#F7F6EF"], [1, GREEN]],
                customdata=counts.to_numpy(),
                text=np.where(corr.notna(), np.round(corr, 2).astype(str), "—"),
                texttemplate="%{text}",
                hovertemplate="%{x}<br>%{y}<br>r=%{z:.2f}<br>n=%{customdata}<extra></extra>",
                showscale=False,
                textfont=dict(size=11),
            )
        )
        fig.update_layout(height=420)
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(tickangle=-45)
        chart(fig, "corr_chart")
        st.caption(" · ".join(f"{aliases[k]} = {label(k)}" for k in keys))
        st.caption(
            T(
                "Pairwise complete observations. Each cell may use different years. At least three paired observations are required; constant series are undefined.",
                "Observations complètes par paire. Les années peuvent varier selon les cellules. Trois observations appariées minimum ; séries constantes non définies.",
            )
        )
        with st.expander(T("Observation counts", "Effectifs par paire")):
            st.dataframe(counts.rename(index=label, columns=label), **WIDTH)
    else:
        st.info(T("Select at least two indicators.", "Sélectionnez au moins deux indicateurs."))
    st.divider()
    st.subheader(T("Simple linear regression", "Régression linéaire simple"))
    left, right = st.columns(2)
    x = left.selectbox(
        T("Explanatory variable X", "Variable explicative X"),
        list(INDICATORS),
        index=5,
        format_func=label,
        key="reg_x",
    )
    y = right.selectbox(
        T("Response variable Y", "Variable expliquée Y"),
        [k for k in INDICATORS if k != x],
        index=([k for k in INDICATORS if k != x].index("GDP_Growth") if x != "GDP_Growth" else 0),
        format_func=label,
        key="reg_y",
    )
    exclude = st.multiselect(
        T("Exclude years for sensitivity analysis", "Exclure des années pour l’analyse de sensibilité"),
        filtered.index.tolist(),
        key="excluded",
    )
    full_pairs, full = regression(filtered, x, y)
    pairs, model = regression(filtered.drop(index=exclude, errors="ignore"), x, y)
    if model is None:
        st.info(
            T(
                "Regression needs at least four paired, non-constant observations.",
                "La régression nécessite au moins quatre observations appariées non constantes.",
            )
        )
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("n", model["n"])
        c2.metric("R²", f'{model["r2"]:.3f}')
        c3.metric(T("Pearson r", "r de Pearson"), f'{model["r"]:.3f}')
        c4.metric("p", f'{model["p"]:.4g}')
        plot = pairs.reset_index()
        fig = px.scatter(plot, x=x, y=y, hover_name="Year", labels={x: label(x), y: label(y)})
        fig.update_traces(marker=dict(color=GREEN, size=10))
        if 2020 in pairs.index:
            fig.add_scatter(
                x=[pairs.loc[2020, x]],
                y=[pairs.loc[2020, y]],
                mode="markers+text",
                text=["2020"],
                textposition="top center",
                name="2020",
                marker=dict(color="#BB573C", size=12),
            )
        xx = np.array([pairs[x].min(), pairs[x].max()])
        fig.add_scatter(
            x=xx,
            y=model["intercept"] + model["slope"] * xx,
            mode="lines",
            name=T("OLS fit", "Ajustement MCO"),
            line=dict(color="#C18A35", width=3),
        )
        fig.update_layout(height=420)
        chart(fig, "reg_chart")
        st.write(
            T("Slope", "Pente")
            + f' = {model["slope"]:.4g} · '
            + T("95% confidence interval", "Intervalle de confiance à 95 %")
            + f' [{model["low"]:.4g}, {model["high"]:.4g}]'
        )
        st.write(
            T("Two-sided test of zero slope (α = 5%)", "Test bilatéral de pente nulle (α = 5 %)")
            + ": "
            + (
                T("reject H₀ under classical assumptions", "rejet de H₀ sous les hypothèses classiques")
                if model["p"] < 0.05
                else T(
                    "fail to reject H₀ under classical assumptions",
                    "non-rejet de H₀ sous les hypothèses classiques",
                )
            )
        )
        if full is not None and exclude:
            st.caption(
                T("Before exclusions", "Avant exclusions")
                + f': r = {full["r"]:.3f} (n={full["n"]}) → r = {model["r"]:.3f} (n={model["n"]})'
            )
        if model["n"] < 15:
            st.warning(
                T(
                    "Small sample. Estimates can be highly unstable.",
                    "Petit échantillon. Les estimations peuvent être très instables.",
                )
            )
        st.subheader(T("Residuals by year", "Résidus par année"))
        fig = go.Figure(
            go.Scatter(
                x=pairs.index, y=model["residual"], mode="markers", marker=dict(color=GREEN, size=8)
            )
        )
        fig.add_hline(y=0, line_dash="dash")
        fig.update_layout(height=290, xaxis_title=Y, yaxis_title=T("Residual", "Résidu"))
        fig.update_xaxes(tickformat="d")
        chart(fig, "residual_chart")
        if model["dw"] is not None:
            st.caption(
                f'Durbin–Watson = {model["dw"]:.2f} · '
                + T(
                    "descriptive diagnostic, not a formal test",
                    "diagnostic descriptif, pas un test formel",
                )
            )
        st.warning(
            T(
                "Classical p-values and intervals assume independent, homoskedastic errors. Annual macroeconomic series can be autocorrelated or nonstationary. Results are exploratory and do not establish causation.",
                "Les valeurs p et intervalles classiques supposent des erreurs indépendantes et homoscédastiques. Les séries macroéconomiques peuvent être autocorrélées ou non stationnaires. Les résultats sont exploratoires et ne démontrent pas de causalité.",
            )
        )

elif page == "data":
    st.subheader(T("Algeria: filtered data", "Algérie : données filtrées"))
    st.dataframe(filtered.rename(columns=label).rename_axis(Y).round(2), **WIDTH)
    st.download_button(
        T("Download CSV", "Télécharger le CSV"),
        filtered.to_csv().encode("utf-8"),
        "algeria_filtered.csv",
        "text/csv",
    )
    st.subheader(T("Coverage by indicator", "Couverture par indicateur"))
    coverage = []
    for key in INDICATORS:
        s = filtered[key].dropna()
        coverage.append(
            {
                T("Indicator", "Indicateur"): label(key),
                T("Available", "Disponibles"): len(s),
                T("Missing", "Manquantes"): len(filtered) - len(s),
                T("Latest in range", "Dernière année"): str(int(s.index.max())) if len(s) else "—",
            }
        )
    st.dataframe(pd.DataFrame(coverage), hide_index=True, **WIDTH)
    st.subheader(T("Data provenance", "Provenance des données"))
    source = data[data.Year.between(start, end)].copy()
    source.Source = source.Source.replace({"CSV": T("Bundled CSV", "CSV intégré"), "WDI API": "WDI API"})
    source.Indicator = source.Indicator.map(label)
    source = source.rename(
        columns={
            "Year": Y,
            "Indicator": T("Indicator", "Indicateur"),
            "Value": T("Value", "Valeur"),
            "Source": "Source",
        }
    ).drop(columns="Country")
    st.dataframe(source, **WIDTH, hide_index=True)
    st.caption(
        T(
            "The bundled Algeria extract covers 2000–2025. API observations supersede matching saved values. Missing API values do not erase saved observations. CSV-only values may be older revisions.",
            "L’extrait algérien intégré couvre 2000–2025. Les observations API remplacent les valeurs enregistrées correspondantes. Les valeurs API manquantes ne les effacent pas ; le CSV peut contenir d’anciennes révisions.",
        )
    )

elif page == "method":
    st.subheader(T("Sources and methodology", "Sources et méthodologie"))
    st.markdown(
        T(
            "Annual World Development Indicators (WDI), World Bank, source ID 2. Select a series to open its official metadata.",
            "Indicateurs du développement dans le monde (WDI), Banque mondiale, source 2. Consultez les métadonnées officielles des séries.",
        )
    )
    for key, (code, *_) in INDICATORS.items():
        st.markdown(f"[{label(key)}](https://data.worldbank.org/indicator/{code}) · `{code}`")
    st.markdown(T("#### Data cleaning and updates", "#### Nettoyage et actualisation"))
    st.write(
        T(
            "Years are aligned on a calendar-year basis. GDP is expressed in billions of current US dollars. Percentage indicators retain their original scale. Null values and API forecasts flagged F are excluded from analysis. API retrieval is attempted on access with a 24-hour cache, plus manual refresh. New years appear when published observations are returned. No background jobs run when the app is asleep; no estimates are generated.",
            "Les années sont alignées sur l’année civile. Le PIB est divisé par un milliard ; les taux conservent leur échelle. Les valeurs manquantes et les prévisions API signalées F sont exclues. L’API est interrogée à l’ouverture avec un cache de 24 heures et une actualisation manuelle. Les nouvelles années apparaissent lorsque des observations publiées sont disponibles. Aucun traitement en arrière-plan lorsque l’application est inactive ; aucune estimation n’est générée.",
        )
    )
    st.markdown(T("#### Pearson correlation", "#### Corrélation de Pearson"))
    st.latex(
        r"r=\frac{\sum_i(x_i-\bar{x})(y_i-\bar{y})}{\sqrt{\sum_i(x_i-\bar{x})^2\sum_i(y_i-\bar{y})^2}}"
    )
    st.write(
        T(
            "The matrix uses pairwise complete years, so sample sizes differ. An index of 100 compares relative changes from a common positive base year.",
            "La matrice utilise les années complètes par paire ; les effectifs varient. Un indice de base 100 compare les évolutions relatives à partir d’une année commune positive.",
        )
    )
    st.markdown(
        T(
            "#### Ordinary least squares and hypothesis testing",
            "#### Moindres carrés ordinaires et tests d’hypothèses",
        )
    )
    st.latex(r"y_i=\beta_0+\beta_1x_i+\varepsilon_i")
    st.latex(r"\hat\beta_1=\frac{\sum_i(x_i-\bar{x})(y_i-\bar{y})}{\sum_i(x_i-\bar{x})^2}")
    st.latex(
        r"R^2=1-\frac{\sum_i(y_i-\hat{y}_i)^2}{\sum_i(y_i-\bar{y})^2},\quad t=\frac{\hat\beta_1}{SE(\hat\beta_1)}"
    )
    st.write(
        T(
            "The two-sided t-test uses n−2 degrees of freedom to evaluate a zero slope. A 95% interval uses the classical standard error. Excluding years lets visitors assess sensitivity. Results are descriptive: trends, confounding and serial dependence can invalidate classical inference. Tests are exploratory and unadjusted for multiple comparisons.",
            "Le test t bilatéral utilise n−2 degrés de liberté pour évaluer une pente nulle. L’intervalle à 95 % utilise l’erreur standard classique. L’exclusion d’années permet d’évaluer la sensibilité. Les tendances, facteurs de confusion et dépendances temporelles peuvent invalider l’inférence classique. Les tests sont exploratoires et non corrigés pour comparaisons multiples.",
        )
    )
    st.markdown(
        "["
        + T("World Bank API documentation", "Documentation de l’API Banque mondiale")
        + "](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581-api-basic-call-structures) · [SciPy linregress](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.linregress.html)"
    )

    st.markdown(T("#### Historical context", "#### Repères historiques"))
    st.markdown(
        f"[2014 · {T('Oil price decline','Baisse des prix du pétrole')}]({OIL_SOURCE}) · [2020 · COVID-19]({COVID_SOURCE})"
    )
else:
    st.subheader(T("About the author", "À propos de l’auteur"))
    a, c = st.columns([1, 3])
    with a:
        if (ROOT / b.AVATAR).is_file():
            st.image(str(ROOT / b.AVATAR), width=150)
        else:
            st.markdown(
                '<div style="border-radius:50%;width:110px;height:110px;display:grid;place-items:center;background:#123C30;color:#F7D670;font-size:32px;font-weight:bold;">SY ⚡</div>',
                unsafe_allow_html=True,
            )
    with c:
        st.markdown(f"### {b.AUTHOR}")
        st.write(
            T(
                "Digital Economy & Data Analysis Student",
                "Étudiant en économie numérique et analyse des données",
            )
        )
        st.markdown(f"[École Supérieure d’Économie d’Oran]({b.SCHOOL_URL})")
        # Local branding overrides the packaged copy of the school emblem.
        # Source: the ESE Oran logo URL in branding.py. No third-party request is needed.
        logo = ROOT / b.SCHOOL_LOGO
        if logo.is_file():
            st.image(str(logo), width=145)
        else:
            emblem = """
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
eu59IH0JJtWgAEYyAAAA
"""
            st.image(b64decode(emblem), width=145)
        st.write(
            T(
                "I created this independent project to explore Algeria’s economic evolution, compare macroeconomic indicators internationally and practice reproducible statistical analysis.",
                "J’ai créé ce projet indépendant pour explorer l’évolution économique de l’Algérie, comparer des indicateurs macroéconomiques à l’international et pratiquer l’analyse statistique reproductible.",
            )
        )
        if b.LINKEDIN_URL:
            st.link_button("LinkedIn", b.LINKEDIN_URL)
        if b.GITHUB_URL:
            st.link_button("GitHub", b.GITHUB_URL)
    st.markdown(T("#### Skills demonstrated", "#### Compétences mobilisées"))
    st.write(
        T(
            "Python · Data cleaning · API integration · Interactive visualization · Descriptive statistics · Regression analysis · Streamlit",
            "Python · Nettoyage de données · Intégration API · Visualisation interactive · Statistiques descriptives · Régression · Streamlit",
        )
    )
    st.caption(
        T(
            "Independent student portfolio project. No institutional endorsement is claimed.",
            "Projet de portfolio étudiant indépendant, sans revendication de soutien institutionnel.",
        )
    )

st.divider()
st.caption(
    f"© {datetime.now(timezone.utc).year} {b.AUTHOR} · {T('Independent student project · World Bank WDI','Projet étudiant indépendant · Banque mondiale WDI')}"
)
st.markdown(f"[LinkedIn]({b.LINKEDIN_URL}) · [GitHub]({REPO})")
