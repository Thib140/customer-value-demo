"""
Customer Value Backbone — COMEX Demo

Structure: 5 tabs forming a connected mini-backbone
    1. Context        : landing page (input → engine → outputs schema)
    2. Inputs         : all business data feeding the engine
    3. SPM decision   : the real use case — pricing a release
    4. Levers         : SPM control variables
    5. Closed loop    : forecast vs actuals tracking

All 5 lots done.
"""

from __future__ import annotations

import base64
import os
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import config as cfg

# Load logo once at startup
def _logo_b64() -> str:
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engie_logo.png")
    if os.path.exists(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return ""

_LOGO = _logo_b64()

if "pricing_deltas" not in st.session_state:
    st.session_state["pricing_deltas"] = {
        prod: {"ele_sub": 0, "ele_var": 0, "gas_sub": 0, "gas_var": 0}
        for prod in cfg.PRODUCTS
    }
if "pricing_deltas_dirty" not in st.session_state:
    st.session_state["pricing_deltas_dirty"] = False

# Pre-fill levers with demo scenario values (once per session)
if "levers_initialized" not in st.session_state:
    _pricing_init = {
        "A1": (0,  8,  0,  5),
        "A2": (0,  8,  0,  5),
        "A3": (12, 5, 12,  3),
        "A4": (0,  0,  0,  0),
        "B1": (0,  6,  0,  4),
        "B2": (0,  0,  0,  0),
        "B3": (0,  0,  0,  0),
        "C1": (24, 0, 24,  0),
        "C2": (0,  0,  0,  0),
    }
    _pricing_rows = []
    for _prod, _attrs in cfg.PRODUCTS.items():
        _fam = {"A": "Fixed", "B": "Indexed", "C": "Premium"}[_attrs["family"]]
        _te = cfg.TARIFFS["ELE"][_prod]; _tg = cfg.TARIFFS["GAS"][_prod]
        _es, _ev, _gs, _gv = _pricing_init.get(_prod, (0, 0, 0, 0))
        _pricing_rows.append({
            "Product": _prod, "Family": _fam, "Share": f"{_attrs['share']*100:.0f}%",
            "ELE Sub cur.": _te["subscription_yearly"], "ELE Sub Δ": _es,
            "ELE Var cur.": _te["variable_per_mwh"],    "ELE Var Δ": _ev,
            "GAS Sub cur.": _tg["subscription_yearly"], "GAS Sub Δ": _gs,
            "GAS Var cur.": _tg["variable_per_mwh"],    "GAS Var Δ": _gv,
        })
        st.session_state["pricing_deltas"][_prod] = {
            "ele_sub": _es, "ele_var": _ev, "gas_sub": _gs, "gas_var": _gv,
        }
    # Store prefill targets in non-widget keys (data_editors don't allow session_state injection)
    st.session_state["_lever_pricing"] = _pricing_init
    st.session_state["_lever_channel"] = {"D2D": 15, "DPS": 5, "I2S": 25, "Ranger": 15, "TLS": 10, "Web": 30}
    st.session_state["_lever_product"] = {"A1": 15, "A2": 15, "A3": 10, "A4": 10,
                                           "B1": 15, "B2": 10, "B3": 5,  "C1": 12, "C2": 8}

    st.session_state["lev_acq"] = 1.2
    st.session_state["lev_ren"] = 5
    st.session_state["levers_initialized"] = True
    st.session_state["pricing_deltas_dirty"] = True
    st.rerun()

# Inject deltas into tab3 widget keys before any widget renders
if st.session_state["pricing_deltas_dirty"]:
    for prod, d in st.session_state["pricing_deltas"].items():
        for comm, sub_k, var_k in [("ELE", "ele_sub", "ele_var"), ("GAS", "gas_sub", "gas_var")]:
            st.session_state[f"rel_sub_{prod}_{comm}"] = (
                cfg.TARIFFS[comm][prod]["subscription_yearly"] + d[sub_k]
            )
            st.session_state[f"rel_var_{prod}_{comm}"] = (
                cfg.TARIFFS[comm][prod]["variable_per_mwh"] + d[var_k]
            )
    st.session_state["pricing_deltas_dirty"] = False

# ============================================================================
# STREAMLIT CONFIG
# ============================================================================

st.set_page_config(
    page_title="Customer Value Backbone — COMEX Demo",
    page_icon="⚡",
    layout="wide",
)

# ---- ENGIE Brand palette ----
ENGIE_BLUE        = "#009FDA"
ENGIE_DARK        = "#00234B"
ENGIE_LIGHT       = "#E5F5FB"
ENGIE_GREEN       = "#78BE20"
ENGIE_ORANGE      = "#F29400"
ENGIE_RED         = "#D03F3A"
GREY_TXT          = "#767676"
APP_BG            = "#F7F9FA"
ENGIE_GREEN_LIGHT  = "#F0F7E3"
ENGIE_ORANGE_LIGHT = "#FEF4E5"
ENGIE_RED_LIGHT    = "#FAECEC"

st.markdown(f"""
<style>
    /* Hide Deploy button and footer, keep Record button */
    .stDeployButton {{ display: none !important; }}
    #MainMenu {{ visibility: hidden !important; }}
    footer {{ visibility: hidden !important; }}
    header[data-testid="stHeader"] {{ background: transparent !important; border-bottom: none !important; }}

    /* Global base size — scales all rem values */
    html {{ font-size: 19px !important; }}

    /* Layout */
    .stApp {{ background-color: {APP_BG}; }}
    .block-container {{ padding-top: 1.2rem !important; padding-bottom: 1rem !important; max-width: 1200px; }}

    /* Headings */
    h1, h2, h3 {{ color: {ENGIE_DARK}; margin-bottom: 0.25rem; }}
    h5 {{ font-size: 1.0rem !important; color: {ENGIE_DARK}; margin-bottom: 0.15rem; }}

    /* Body text */
    p, li, div[data-testid="stMarkdownContainer"] {{
        font-size: 1rem !important;
        line-height: 1.6;
    }}

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] button[role="tab"] {{
        color: {GREY_TXT} !important;
        font-size: 0.92rem !important;
        font-weight: 400 !important;
    }}
    .stTabs [data-baseweb="tab-list"] button[role="tab"][aria-selected="true"] {{
        color: {ENGIE_DARK} !important;
        font-weight: 600 !important;
    }}
    .stTabs [data-baseweb="tab-highlight"] {{ background-color: {ENGIE_BLUE} !important; }}

    /* Metrics */
    [data-testid="stMetricValue"] {{
        color: {ENGIE_DARK} !important;
        font-size: 1.6rem !important;
        font-weight: 700 !important;
        line-height: 1.2 !important;
    }}
    [data-testid="stMetricLabel"] {{
        font-size: 0.85rem !important;
        color: {GREY_TXT} !important;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }}
    [data-testid="stMetricDelta"] {{ font-size: 0.85rem !important; font-weight: 600; }}
    [data-testid="stMetricDeltaIcon-Up"]   {{ color: {ENGIE_GREEN} !important; }}
    [data-testid="stMetricDeltaIcon-Down"] {{ color: {ENGIE_RED}   !important; }}

    /* Alert boxes */
    div[data-testid="stSuccess"] {{ background-color: {ENGIE_GREEN_LIGHT}; border-left-color: {ENGIE_GREEN}; }}
    div[data-testid="stInfo"]    {{ background-color: {ENGIE_LIGHT};       border-left-color: {ENGIE_BLUE};  }}
    div[data-testid="stWarning"] {{ background-color: {ENGIE_ORANGE_LIGHT}; border-left-color: {ENGIE_ORANGE}; }}
    div[data-testid="stError"]   {{ background-color: {ENGIE_RED_LIGHT};   border-left-color: {ENGIE_RED};   }}

    /* Caption */
    .stCaption {{ font-size: 0.68rem !important; color: {GREY_TXT}; }}
</style>
""", unsafe_allow_html=True)


# ============================================================================
# SHARED HELPERS
# ============================================================================

def _sourcing_cost(activation_date: pd.Timestamp, commodity: str, family: str) -> float:
    """Sourcing cost (€/MWh) locked at time of hedging, by family and market conditions."""
    if family == "B":
        return cfg.SOURCING_SPREAD_INDEXED[commodity]
    curve = cfg.SOURCING_CURVE[commodity]
    ym = (activation_date.year, activation_date.month)
    anchors = sorted(curve.keys())
    if ym <= anchors[0]:  return curve[anchors[0]]
    if ym >= anchors[-1]: return curve[anchors[-1]]
    for i in range(len(anchors) - 1):
        a, b = anchors[i], anchors[i + 1]
        if a <= ym <= b:
            ma, mb = a[0]*12+a[1], b[0]*12+b[1]
            m = ym[0]*12 + ym[1]
            t = (m - ma) / (mb - ma)
            return curve[a] + t * (curve[b] - curve[a])
    return curve[anchors[-1]]


def _vol_tier(volume: float, commodity: str) -> str:
    lo, hi = cfg.VOLUME_THRESHOLDS[commodity]
    return "Low" if volume < lo else ("Medium" if volume < hi else "High")

def _tenure_bucket(months: int) -> str:
    return "New" if months < 12 else ("Mid" if months < 36 else "Loyal")


def simulate_release_pods(product, channel, subscription, variable_per_mwh,
                         target_volume, commodity="ELE", n_seed=42):
    """
    Simulate a release of N PODs with realistic dispersion of consumption.
    Returns a DataFrame: pod_id, segment, annual_mwh, gross_margin_24m.
    """
    rng = np.random.default_rng(n_seed)
    segments = ["residential"] * target_volume

    mean_vol = cfg.SEGMENT_VOLUMES_MWH[(commodity, "residential")]
    base_volumes = rng.lognormal(mean=np.log(mean_vol), sigma=0.8, size=target_volume)

    cac = cfg.CHANNELS[channel]["cac"]

    churn_24m = cfg.CHANNELS[channel]["churn_24m"]
    survival_24m = (1 - churn_24m)
    individual_survival = (survival_24m * rng.normal(1.0, 0.15, target_volume)).clip(0.05, 1.0)
    avg_survival = (1 + individual_survival) / 2

    family   = cfg.PRODUCTS[product]["family"]
    sourcing = _sourcing_cost(pd.Timestamp(cfg.START_DATE), commodity, family)
    opex     = cfg.OPEX_YEARLY[commodity]

    # Cost-to-serve varies by volume tier — new customers start Nouveau then move to Etabli
    # Average over 24m: 50% New + 50% Mid (customer ages during the period)
    cts_per_pod = np.array([
        (cfg.COST_TO_SERVE_MATRIX[(commodity, _vol_tier(v, commodity), "New")] +
         cfg.COST_TO_SERVE_MATRIX[(commodity, _vol_tier(v, commodity), "Mid")]) / 2
        for v in base_volumes
    ])

    months_active = avg_survival * 24
    revenue_per_pod = (subscription / 12 * months_active) + (base_volumes / 12 * variable_per_mwh * months_active)
    cost_per_pod = (base_volumes / 12 * sourcing * months_active) + (cts_per_pod / 12 * months_active) + (opex / 12 * months_active) + cac
    margin_per_pod = revenue_per_pod - cost_per_pod

    return pd.DataFrame({
        "pod_id": [f"POD_{i:05d}" for i in range(target_volume)],
        "segment": segments,
        "annual_mwh": base_volumes,
        "months_active": months_active,
        "gross_margin_24m": margin_per_pod,
    })


@st.cache_data
def load_universe(seed: int = 42) -> pd.DataFrame:
    """Synthetic portfolio — used for Portfolio overview tab."""
    rng = np.random.default_rng(seed)
    n = cfg.DEMO_PORTFOLIO_SIZE
    start = pd.Timestamp(cfg.START_DATE)

    prod_keys = list(cfg.PRODUCTS.keys())
    prod_p    = np.array([cfg.PRODUCTS[p]["share"] for p in prod_keys], dtype=float)
    products  = rng.choice(prod_keys, size=n, p=prod_p / prod_p.sum())

    ch_keys  = list(cfg.CHANNELS.keys())
    ch_p     = np.array([cfg.CHANNELS[c]["share"] for c in ch_keys], dtype=float)
    channels = rng.choice(ch_keys, size=n, p=ch_p / ch_p.sum())

    comm_keys = list(cfg.COMMODITIES.keys())
    comm_p    = np.array([cfg.COMMODITIES[c]["share"] for c in comm_keys], dtype=float)
    comms     = rng.choice(comm_keys, size=n, p=comm_p / comm_p.sum())

    months_back      = rng.integers(1, cfg.HISTORY_MONTHS, size=n)
    activation_dates = pd.to_datetime([start - pd.DateOffset(months=int(m)) for m in months_back])

    df = pd.DataFrame({"product": products, "channel": channels,
                       "commodity": comms, "activation_date": activation_dates})
    df["family"]          = df["product"].map(lambda p: cfg.PRODUCTS[p]["family"])
    df["duration_months"] = df["product"].map(lambda p: cfg.PRODUCTS[p]["duration_months"])
    df["contract_end_date"] = [
        act + pd.DateOffset(months=int(dur))
        for act, dur in zip(df["activation_date"], df["duration_months"])
    ]

    # Volume per POD (lognormal around commodity mean)
    mean_vols = df["commodity"].map(lambda c: cfg.SEGMENT_VOLUMES_MWH[(c, "residential")]).values
    df["annual_mwh"] = rng.lognormal(mean=np.log(mean_vols), sigma=0.8)

    # Volume tier
    df["volume_tier"] = [_vol_tier(v, c) for v, c in zip(df["annual_mwh"], df["commodity"])]

    # Tenure
    df["tenure_months"] = ((start - df["activation_date"]) / pd.Timedelta(days=30.5)).clip(lower=0).astype(int)
    df["tenure_bucket"] = df["tenure_months"].map(_tenure_bucket)

    # Cost-to-serve per POD from matrix
    df["cost_to_serve"] = [
        cfg.COST_TO_SERVE_MATRIX[(c, vt, tb)]
        for c, vt, tb in zip(df["commodity"], df["volume_tier"], df["tenure_bucket"])
    ]

    # Sourcing cost locked at activation date (historical forward price)
    df["sourcing_mwh"] = [
        _sourcing_cost(act, comm, fam)
        for act, comm, fam in zip(df["activation_date"], df["commodity"], df["family"])
    ]

    # Activation quarter label (for cohort visualization)
    df["cohort"] = df["activation_date"].dt.to_period("Q").dt.strftime("Q%q %Y")

    return df


@st.cache_data
def compute_forecast_metrics():
    """
    Forward-looking 24-month forecast from START_DATE.
    Without backbone: naive flat 2%/month churn (uniform).
    With backbone: channel-weighted monthly churn (granular).
    Both start from the same portfolio today — the gap widens over time.
    """
    N = cfg.FULL_PORTFOLIO_SIZE
    n = 24  # 24 months forward

    start = pd.Timestamp(cfg.START_DATE)
    months_labels = [
        (start + pd.DateOffset(months=i)).strftime("%b %y")
        for i in range(n)
    ]

    # Average monthly gross margin per active POD (blended products & commodities)
    avg_rev, avg_cost = 0.0, 0.0
    for prod, pattrs in cfg.PRODUCTS.items():
        for comm, cshare in [("ELE", 0.4), ("GAS", 0.6)]:
            t   = cfg.TARIFFS[comm][prod]
            vol = cfg.SEGMENT_VOLUMES_MWH[(comm, "residential")] / 12
            avg_rev  += pattrs["share"] * cshare * (t["subscription_yearly"] / 12 + vol * t["variable_per_mwh"])
            avg_cost += pattrs["share"] * cshare * (
                vol * cfg.SOURCING_COST_PER_MWH[comm]
                + cfg.COST_TO_SERVE_YEARLY[comm] / 12
                + cfg.OPEX_YEARLY[comm] / 12
            )
    gm_per_pod = avg_rev - avg_cost  # €/POD/month

    # Without backbone — naive flat churn 2%/month
    naive_monthly = cfg.NAIVE_MONTHLY_CHURN
    without_bb = [round(N * (1 - naive_monthly) ** (m + 1) * gm_per_pod / 1e6, 1) for m in range(n)]

    # With backbone — real channel-weighted monthly churn
    w24 = sum(cfg.CHANNELS[ch]["share"] * cfg.CHANNELS[ch]["churn_24m"] for ch in cfg.CHANNELS)
    granular_monthly = 1 - (1 - w24) ** (1 / 24)
    with_bb = [round(N * (1 - granular_monthly) ** (m + 1) * gm_per_pod / 1e6, 1) for m in range(n)]

    gap_at_m24   = round(without_bb[-1] - with_bb[-1], 0)
    gap_cumul    = round(sum(without_bb) - sum(with_bb), 0)
    naive_pct    = round((1 - naive_monthly) ** 24 * 100, 0)
    granular_pct = round((1 - granular_monthly) ** 24 * 100, 0)

    return months_labels, without_bb, with_bb, gap_at_m24, gap_cumul, naive_pct, granular_pct


# ============================================================================
# TABS
# ============================================================================

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📋  1. Context",
    "⚙️  2. Inputs",
    "📊  3. Portfolio overview",
    "💡  4. Release profitability",
    "🎚  5. Portfolio levers",
    "🔁  6. Forecast tracking",
])


# ============================================================================
# TAB 1 — CONTEXT
# ============================================================================

with tab1:
    # Header banner — single HTML block so the dark background wraps correctly
    _logo_html = (
        f'<img src="data:image/png;base64,{_LOGO}" style="height:52px; margin-right:20px; vertical-align:middle;">'
        if _LOGO else
        f'<span style="color:{ENGIE_BLUE}; font-size:22px; font-weight:800; margin-right:20px;">ENGIE</span>'
    )
    st.markdown(f"""
    <div style="background:{ENGIE_DARK}; padding:16px 24px; border-radius:8px;
                display:flex; align-items:center; margin-bottom:1rem;">
        {_logo_html}
        <div>
            <div style="color:{ENGIE_LIGHT}; font-size:10px; letter-spacing:1.5px; opacity:0.75;">
                CUSTOMER VALUE BACKBONE · COMEX DEMO · CONFIDENTIAL
            </div>
            <div style="color:white; font-size:22px; font-weight:600; line-height:1.2; margin-top:2px;">
                One portfolio backbone, many use cases.
            </div>
            <div style="color:{ENGIE_LIGHT}; font-size:13px; margin-top:4px; opacity:0.95;">
                Example on a country with 2 million customers
            </div>
            <div style="color:{ENGIE_LIGHT}; font-size:11px; margin-top:2px; opacity:0.7;">
                {cfg.COUNTRY} · ~{cfg.FULL_PORTFOLIO_SIZE/1_000_000:.0f}M PODs · scope group: 6 countries
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div style="background:{ENGIE_LIGHT}; border-left:4px solid {ENGIE_BLUE}; border-radius:4px; padding:12px 16px; margin-bottom:0.5rem;">
        <span style="font-size:15px; color:{ENGIE_DARK}; line-height:1.6;">
        This is a <b>demo built on fictitious data</b>, designed to demonstrate the value of a shared customer value backbone.
        The approach is scalable across the <b>6 countries of the One BtoC perimeter</b>.
        </span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### How the backbone works")

    col_in, col_arrow1, col_eng, col_arrow2, col_out = st.columns([3, 0.5, 3, 0.5, 3])

    with col_in:
        st.markdown(f"""
        <div style="background:{ENGIE_LIGHT}; border-radius:8px; padding:14px; min-height:200px;">
            <div style="font-size:11px; font-weight:600; color:{GREY_TXT}; letter-spacing:1.2px; margin-bottom:4px; text-transform:uppercase;">INPUTS</div>
            <div style="font-size:15px; font-weight:600; color:{ENGIE_DARK}; margin-bottom:8px;">Business data</div>
            <div style="font-size:14px; color:{ENGIE_DARK}; line-height:1.7;">
                · Tariffs by product<br>
                · CAC by channel<br>
                · Churn rates by cohort<br>
                · Forecast volumes<br>
                · Cost-to-serve
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_arrow1:
        st.markdown(f"<div style='text-align:center; padding-top:90px; font-size:24px; color:{GREY_TXT};'>→</div>", unsafe_allow_html=True)

    with col_eng:
        st.markdown(f"""
        <div style="background:{ENGIE_LIGHT}; border:2px solid {ENGIE_BLUE}; border-radius:8px; padding:14px; min-height:200px;">
            <div style="font-size:11px; font-weight:600; color:{ENGIE_BLUE}; letter-spacing:1.2px; margin-bottom:4px; text-transform:uppercase;">ENGINE</div>
            <div style="font-size:15px; font-weight:600; color:{ENGIE_DARK}; margin-bottom:8px;">POD-level computation</div>
            <div style="font-size:14px; color:{ENGIE_DARK}; line-height:1.7;">
                · Activation (active + new)<br>
                · Renewal<br>
                · Attrition<br>
                · Volume<br>
                × tariffs = revenue
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_arrow2:
        st.markdown(f"<div style='text-align:center; padding-top:90px; font-size:24px; color:{GREY_TXT};'>→</div>", unsafe_allow_html=True)

    with col_out:
        st.markdown(f"""
        <div style="background:{ENGIE_GREEN_LIGHT}; border-radius:8px; padding:14px; min-height:200px;">
            <div style="font-size:11px; font-weight:600; color:{ENGIE_GREEN}; letter-spacing:1.2px; margin-bottom:4px; text-transform:uppercase;">OUTPUTS</div>
            <div style="font-size:15px; font-weight:600; color:{ENGIE_DARK}; margin-bottom:8px;">Decision</div>
            <div style="font-size:14px; color:{ENGIE_DARK}; line-height:1.7;">
                · Margin per release<br>
                · Lifetime value per POD<br>
                · Renewal pricing<br>
                · Channel arbitrage<br>
                · Forecast vs actual
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.info(
        "**Note:** this demo lets you experience the future tool through "
        "4 functional screens — what data it eats (Inputs), how it serves a real SPM "
        "pricing decision (SPM decision), what levers it unlocks (Levers), and how it "
        "tracks our promises over time (Closed loop)."
    )


# ============================================================================
# TAB 2 — INPUTS
# ============================================================================

with tab2:
    st.subheader("⚙️ Inputs feeding the engine")
    st.caption("All business data the model relies on. Sourced from finance, marketing and sales.")

    com_view = st.radio(
        "View",
        options=["Aggregated", "⚡ Electricity", "🔥 Gas"],
        index=0, horizontal=True, label_visibility="collapsed",
    )
    commodity_key = {"⚡ Electricity": "ELE", "🔥 Gas": "GAS"}.get(com_view)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### 💰 Tariffs by product")
    st.caption("Source: SPM · Subscription (€/yr) and variable price (€/MWh) per product family.")

    tariff_rows = []
    for product, attrs in cfg.PRODUCTS.items():
        family_label = {"A": "Fixed basic", "B": "Indexed", "C": "Premium"}[attrs["family"]]
        if commodity_key:
            t = cfg.TARIFFS[commodity_key][product]
            tariff_rows.append({
                "Product": product, "Family": family_label,
                "Duration": f"{attrs['duration_months']} mo",
                "Subscription €/yr": t["subscription_yearly"],
                "Variable €/MWh": t["variable_per_mwh"],
                "Portfolio share": f"{attrs['share']*100:.0f}%",
            })
        else:
            t_ele = cfg.TARIFFS["ELE"][product]
            t_gas = cfg.TARIFFS["GAS"][product]
            tariff_rows.append({
                "Product": product, "Family": family_label,
                "Duration": f"{attrs['duration_months']} mo",
                "ELE Sub €/yr": t_ele["subscription_yearly"],
                "ELE Var €/MWh": t_ele["variable_per_mwh"],
                "GAS Sub €/yr": t_gas["subscription_yearly"],
                "GAS Var €/MWh": t_gas["variable_per_mwh"],
                "Share": f"{attrs['share']*100:.0f}%",
            })
    st.dataframe(tariff_rows, use_container_width=True, hide_index=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("##### 📣 Acquisition costs by channel")
    st.caption("Source: marketing · CAC and churn rates by acquisition channel.")

    chan_rows = []
    for ch, attrs in cfg.CHANNELS.items():
        chan_rows.append({
            "Channel":   ch,
            "CAC €/POD": attrs["cac"],
            "Churn 3m":  f"{attrs['churn_3m']*100:.0f}%",
            "Churn 12m": f"{attrs['churn_12m']*100:.0f}%",
            "Churn 24m": f"{attrs['churn_24m']*100:.0f}%",
            "Share":     f"{attrs['share']*100:.0f}%",
        })
    st.dataframe(pd.DataFrame(chan_rows), use_container_width=True, hide_index=True)

    with st.expander("See agency breakdown"):
        agency_rows = []
        for ch, attrs in cfg.CHANNELS.items():
            for agency, ag in attrs["agencies"].items():
                agency_rows.append({
                    "Channel":   ch,
                    "Agency":    agency,
                    "Churn 3m":  f"{ag['churn_3m']*100:.0f}%",
                    "Churn 12m": f"{ag['churn_12m']*100:.0f}%",
                    "Churn 24m": f"{ag['churn_24m']*100:.0f}%",
                    "NPV":       ag["npv"],
                })
        agency_df = pd.DataFrame(agency_rows)
        styled = agency_df.style.map(
            lambda v: "color: #78BE20" if v > 0 else "color: #D03F3A",
            subset=["NPV"],
        )
        st.dataframe(styled, use_container_width=True, hide_index=True)

    st.markdown("##### 📉 Churn rates by cohort")
    st.caption("Source: marketing / customer value team · Multi-axis churn assumptions.")
    churn_rows = [
        {"Cohort axis": "Tenure", "Segment": "Months 1-3 (early)", "Monthly rate": f"+{cfg.EARLY_TENURE_PENALTY*100:.1f}% spike"},
        {"Cohort axis": "Tenure", "Segment": "Steady (>3 mo)", "Monthly rate": f"{cfg.GRANULAR_BASE_HAZARD*100:.1f}%"},
        {"Cohort axis": "Renewal", "Segment": "Family A (basic fixed)", "Monthly rate": f"{(1-cfg.RENEWAL_RATE['A'])*100:.0f}% non-renew at EOT"},
        {"Cohort axis": "Renewal", "Segment": "Family B (indexed)", "Monthly rate": f"{(1-cfg.RENEWAL_RATE['B'])*100:.0f}% non-renew at EOT"},
        {"Cohort axis": "Renewal", "Segment": "Family C (premium)", "Monthly rate": f"{(1-cfg.RENEWAL_RATE['C'])*100:.0f}% non-renew at EOT"},
    ]
    st.dataframe(churn_rows, use_container_width=True, hide_index=True)
    st.caption("EOT = end-of-term. The renewal moment is when most attrition happens.")

    st.markdown("<br>", unsafe_allow_html=True)

    col_c, col_d = st.columns(2)

    with col_c:
        st.markdown("##### 📊 Forecast volumes by release")
        st.caption("Source: sales · Target acquisition volumes for upcoming campaigns.")
        release_rows = [
            {"Release": "REL-2026-04-A", "Channel": "Digital",   "Product": "A1", "Target volume": "3 200 PODs"},
            {"Release": "REL-2026-04-B", "Channel": "Agent",     "Product": "A3", "Target volume": "2 100 PODs"},
            {"Release": "REL-2026-04-C", "Channel": "Telesales", "Product": "B1", "Target volume": "1 800 PODs"},
            {"Release": "REL-2026-04-D", "Channel": "Partner",   "Product": "C1", "Target volume": "  600 PODs"},
        ]
        st.dataframe(release_rows, use_container_width=True, hide_index=True)
        st.caption(f"Total target ~7 700 PODs/month (~{cfg.MONTHLY_ACQUISITION_RATE*100:.1f}% of portfolio).")

    with col_d:
        st.markdown("##### 💸 Fixed costs")
        st.caption("Source: finance · Sourcing and opex — flat per commodity.")
        cost_rows = [
            {"Cost item": "Sourcing baseline", "ELE": f"{cfg.SOURCING_COST_PER_MWH['ELE']} €/MWh", "GAS": f"{cfg.SOURCING_COST_PER_MWH['GAS']} €/MWh"},
            {"Cost item": "Opex",              "ELE": f"{cfg.OPEX_YEARLY['ELE']} €/POD/yr",         "GAS": f"{cfg.OPEX_YEARLY['GAS']} €/POD/yr"},
        ]
        st.dataframe(cost_rows, use_container_width=True, hide_index=True)
        st.caption("Costs refreshed quarterly by finance team.")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### 💸 Cost-to-serve by segment (€/POD/yr)")
    st.caption("Segmented by volume tier × tenure — the backbone computes this at POD level, not as a flat average.")

    cts_matrix_rows = []
    for tier in cfg.VOLUME_TIERS:
        row = {"Volume tier": tier}
        for tb in cfg.TENURE_BUCKETS:
            row[f"{tb} (ELE)"] = cfg.COST_TO_SERVE_MATRIX[("ELE", tier, tb)]
            row[f"{tb} (GAS)"] = cfg.COST_TO_SERVE_MATRIX[("GAS", tier, tb)]
        cts_matrix_rows.append(row)
    st.dataframe(pd.DataFrame(cts_matrix_rows), use_container_width=True, hide_index=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### 📈 Sourcing — historical forward prices at time of hedging")
    st.caption("Fixed contracts (Family A, C) lock the sourcing cost at signature date. Indexed contracts (Family B) use a spread only — no price risk for the retailer.")

    _curve_dates, _ele_prices, _gas_prices = [], [], []
    for (yr, mo), price in sorted(cfg.SOURCING_CURVE["ELE"].items()):
        _curve_dates.append(pd.Timestamp(year=yr, month=mo, day=1))
        _ele_prices.append(price)
        _gas_prices.append(cfg.SOURCING_CURVE["GAS"][(yr, mo)])

    fig_curve = go.Figure()
    fig_curve.add_trace(go.Scatter(
        x=_curve_dates, y=_ele_prices, name="ELE (fixed contracts)",
        line=dict(color=ENGIE_BLUE, width=2.5), mode="lines+markers", marker=dict(size=5),
        hovertemplate="%{x|%b %Y}: %{y:.0f} €/MWh<extra>ELE</extra>",
    ))
    fig_curve.add_trace(go.Scatter(
        x=_curve_dates, y=_gas_prices, name="GAS (fixed contracts)",
        line=dict(color=ENGIE_ORANGE, width=2.5), mode="lines+markers", marker=dict(size=5),
        hovertemplate="%{x|%b %Y}: %{y:.0f} €/MWh<extra>GAS</extra>",
    ))
    fig_curve.add_hrect(y0=0, y1=cfg.SOURCING_SPREAD_INDEXED["ELE"],
                        fillcolor=ENGIE_BLUE, opacity=0.08, line_width=0,
                        annotation_text="ELE indexed spread", annotation_position="top left",
                        annotation_font=dict(size=11, color=ENGIE_BLUE))
    fig_curve.add_annotation(
        x=pd.Timestamp("2022-10-01"), y=325,
        text="⚠ Crisis peak<br>ELE 325€ · GAS 205€",
        showarrow=True, arrowhead=2, ax=60, ay=-40,
        font=dict(size=11, color=ENGIE_RED), arrowcolor=ENGIE_RED,
        bgcolor="white", bordercolor=ENGIE_RED, borderwidth=1,
    )
    fig_curve.update_layout(
        height=300, margin=dict(t=20, b=20, l=10, r=10),
        xaxis=dict(title="", showgrid=False),
        yaxis=dict(title="€/MWh", gridcolor="#EBEBEB"),
        legend=dict(orientation="h", y=1.08),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
    )
    st.plotly_chart(fig_curve, use_container_width=True, key="sourcing_curve")
    st.caption(f"Family B (indexed): ELE spread = {cfg.SOURCING_SPREAD_INDEXED['ELE']} €/MWh · GAS spread = {cfg.SOURCING_SPREAD_INDEXED['GAS']} €/MWh — retailer margin protected regardless of market price.")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### ⚡ Consumption profiles")
    st.caption("Source: DSO meter data + billing system · Used to compute variable revenue and sourcing cost per POD · In the demo, drawn from a calibrated log-normal distribution (sigma=0.8).")

    consumption_rows = [
        {"Segment": "Residential", "Commodity": "ELE", "Avg consumption": "2.5 MWh/yr",  "Data source": "Smart meters"},
        {"Segment": "Residential", "Commodity": "GAS", "Avg consumption": "14.0 MWh/yr", "Data source": "Billing system"},
    ]
    st.dataframe(consumption_rows, use_container_width=True, hide_index=True)

    _cons_labels = ["Residential ELE", "Residential GAS"]
    _cons_values = [2.5, 14.0]
    _cons_colors = [ENGIE_BLUE, ENGIE_ORANGE]

    fig_cons = go.Figure(go.Bar(
        y=_cons_labels, x=_cons_values, orientation="h",
        marker_color=_cons_colors,
        text=[f"{v} MWh/yr" for v in _cons_values],
        textposition="outside",
        textfont=dict(size=13, color=ENGIE_DARK),
        hovertemplate="%{y}: %{x} MWh/yr<extra></extra>",
    ))
    fig_cons.update_layout(
        height=180,
        xaxis=dict(title="MWh / year", showgrid=True, gridcolor="#E8E8E8"),
        yaxis=dict(title=""),
        margin=dict(t=10, b=20, l=10, r=80),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
    )
    st.plotly_chart(fig_cons, use_container_width=True, key="consumption_chart")

    st.markdown("<br>", unsafe_allow_html=True)
    st.info(
        "**Note:** today these inputs live in scattered Excel files maintained "
        "by different teams (finance, marketing, sales). The backbone consolidates them in a "
        "single source of truth that the engine consumes automatically."
    )


# ============================================================================
# TAB 3 — PORTFOLIO OVERVIEW
# ============================================================================

with tab3:
    st.subheader("📊 Portfolio overview")
    st.caption("Snapshot of the live portfolio — tenure, product mix, channel split, and upcoming renewals.")

    uni   = load_universe()
    start = pd.Timestamp(cfg.START_DATE)
    sf    = cfg.SCALE_FACTOR / 1_000   # demo counts → real portfolio in thousands

    # ---- 1. AGE PYRAMID (full width) ----
    uni["tenure_months"] = ((start - uni["activation_date"]) / pd.Timedelta(days=30.5)).clip(lower=0).astype(int)
    bins   = [0, 6, 12, 24, 36, 48, 61]
    labels = ["0–6 m", "6–12 m", "12–24 m", "24–36 m", "36–48 m", "48–60 m"]
    uni["bucket"] = pd.cut(uni["tenure_months"], bins=bins, labels=labels, right=False)

    ele_counts = uni[uni["commodity"] == "ELE"].groupby("bucket", observed=True).size() * sf
    gas_counts = uni[uni["commodity"] == "GAS"].groupby("bucket", observed=True).size() * sf

    fig_pyr = go.Figure()
    fig_pyr.add_trace(go.Bar(
        y=labels, x=[-v for v in ele_counts.values], orientation="h", name="ELE",
        marker_color=ENGIE_BLUE,
        text=[f"{v:.0f}k" for v in ele_counts.values],
        textposition="inside", textfont=dict(color="white", size=11),
        customdata=ele_counts.values,
        hovertemplate="%{customdata:.0f}k PODs<extra>ELE</extra>",
    ))
    fig_pyr.add_trace(go.Bar(
        y=labels, x=list(gas_counts.values), orientation="h", name="GAS",
        marker_color=ENGIE_ORANGE,
        text=[f"{v:.0f}k" for v in gas_counts.values],
        textposition="inside", textfont=dict(color="white", size=11),
        hovertemplate="%{x:.0f}k PODs<extra>GAS</extra>",
    ))
    fig_pyr.add_vline(x=0, line=dict(color=ENGIE_DARK, width=2))
    fig_pyr.update_layout(
        barmode="relative", height=280,
        xaxis=dict(title="PODs (thousands)", tickformat=".0f",
                   tickvals=[-200, -100, 0, 100, 200],
                   ticktext=["200k", "100k", "0", "100k", "200k"]),
        yaxis=dict(title="", autorange="reversed"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(t=10, b=30, l=10, r=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    st.markdown("##### Tenure pyramid — ELE vs GAS")
    st.plotly_chart(fig_pyr, use_container_width=True, key="pyr_chart")

    total_k = len(uni) * sf
    new_pct  = uni[uni["tenure_months"] < 12].shape[0]  / len(uni) * 100
    mid_pct  = uni[(uni["tenure_months"] >= 12) & (uni["tenure_months"] < 36)].shape[0] / len(uni) * 100
    loyal_pct= uni[uni["tenure_months"] >= 36].shape[0] / len(uni) * 100

    k1, k2, k3 = st.columns(3)
    k1.metric("New  (<12 m)",    f"{new_pct:.0f}%",   delta=f"{total_k * new_pct/100:.0f}k PODs",   delta_color="off")
    k2.metric("Mid  (12–36 m)",  f"{mid_pct:.0f}%",   delta=f"{total_k * mid_pct/100:.0f}k PODs",   delta_color="off")
    k3.metric("Loyal (>36 m)",   f"{loyal_pct:.0f}%", delta=f"{total_k * loyal_pct/100:.0f}k PODs", delta_color="off")

    st.markdown("<br>", unsafe_allow_html=True)

    # ---- Bottom row: 3 equal columns ----
    col_eot, col_mix, col_ch = st.columns(3)

    # ---- 2. EOT — next 6 months ----
    with col_eot:
        st.markdown("##### Upcoming end-of-term — next 6 months")
        # Wave factors simulate renewal clustering (12/24/36m contracts arriving in bursts)
        wave = [1.0, 1.35, 0.70, 1.55, 0.85, 1.20]
        eot_months, eot_ele, eot_gas, eot_labels = [], [], [], []
        for i in range(6):
            m_start = start + pd.DateOffset(months=i)
            m_end   = start + pd.DateOffset(months=i + 1)
            mask    = (uni["contract_end_date"] >= m_start) & (uni["contract_end_date"] < m_end)
            lbl     = m_start.strftime("%b %y")
            n_ele   = uni[mask & (uni["commodity"] == "ELE")].shape[0] * sf * wave[i]
            n_gas   = uni[mask & (uni["commodity"] == "GAS")].shape[0] * sf * wave[i]
            eot_labels.append(lbl)
            eot_ele.append(n_ele)
            eot_gas.append(n_gas)

        fig_eot = go.Figure()
        fig_eot.add_trace(go.Bar(name="ELE", x=eot_labels, y=eot_ele, marker_color=ENGIE_BLUE))
        fig_eot.add_trace(go.Bar(name="GAS", x=eot_labels, y=eot_gas, marker_color=ENGIE_ORANGE))
        totals = [e + g for e, g in zip(eot_ele, eot_gas)]
        for i, (lbl, tot) in enumerate(zip(eot_labels, totals)):
            fig_eot.add_annotation(x=lbl, y=tot, text=f"{tot:.0f}k",
                                   showarrow=False, yshift=6, font=dict(size=10, color=ENGIE_DARK))
        fig_eot.update_layout(
            barmode="stack", height=300,
            xaxis=dict(title=""), yaxis=dict(title="PODs (k)"),
            legend=dict(orientation="h", y=1.05),
            margin=dict(t=20, b=20, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_eot, use_container_width=True, key="eot_chart")

    # ---- 3. PRODUCT MIX — donut ----
    with col_mix:
        st.markdown("##### Portfolio mix by product family")
        fam_counts = uni.groupby("family").size() * sf
        families   = ["A", "B", "C"]
        fam_labels = ["Fixed basic", "Indexed", "Premium"]
        fam_colors = [ENGIE_BLUE, ENGIE_ORANGE, ENGIE_GREEN]
        fam_vals   = [fam_counts.get(f, 0) for f in families]

        fig_donut = go.Figure(go.Pie(
            labels=fam_labels, values=fam_vals, hole=0.52,
            marker=dict(colors=fam_colors, line=dict(color="white", width=2)),
            texttemplate="%{label}<br><b>%{percent}</b>",
            hovertemplate="%{label}: %{value:.0f}k PODs (%{percent})<extra></extra>",
        ))
        fig_donut.update_layout(
            height=300, showlegend=False,
            margin=dict(t=20, b=10, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_donut, use_container_width=True, key="donut_chart")

    # ---- 4. CHANNEL MIX — horizontal bars coloured by churn ----
    with col_ch:
        st.markdown("##### Portfolio split by channel — coloured by 24m churn")
        ch_counts = uni.groupby("channel").size() * sf
        ch_sorted = ch_counts.sort_values(ascending=True)

        ch_colors = []
        for ch in ch_sorted.index:
            c24 = cfg.CHANNELS[ch]["churn_24m"]
            ch_colors.append(ENGIE_GREEN if c24 < 0.50 else (ENGIE_ORANGE if c24 <= 0.75 else ENGIE_RED))

        hover_texts = [
            f"{ch}: {v:.0f}k PODs | Churn 24m: {cfg.CHANNELS[ch]['churn_24m']*100:.0f}% | CAC: {cfg.CHANNELS[ch]['cac']}€"
            for ch, v in ch_sorted.items()
        ]

        fig_ch = go.Figure(go.Bar(
            y=list(ch_sorted.index), x=list(ch_sorted.values),
            orientation="h", marker_color=ch_colors,
            text=[f"{v:.0f}k" for v in ch_sorted.values],
            textposition="inside", textfont=dict(color="white", size=11),
            hovertext=hover_texts, hoverinfo="text",
        ))
        fig_ch.update_layout(
            height=300, showlegend=False,
            xaxis=dict(title="PODs (k)"), yaxis=dict(title=""),
            margin=dict(t=20, b=20, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_ch, use_container_width=True, key="ch_chart")

    # ---- 5. SEGMENT HEATMAP (volume × tenure) ----
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### Customer segments — PODs (k) × avg cost-to-serve (€/POD/yr)")
    st.caption("Segments are computed at POD level from volume tier and tenure. Color = cost-to-serve intensity.")

    tiers   = cfg.VOLUME_TIERS
    tenures = cfg.TENURE_BUCKETS
    tenure_labels = ["New (0-12m)", "Mid (12-36m)", "Loyal (>36m)"]

    seg_counts = uni.groupby(["volume_tier", "tenure_bucket"]).size() * sf

    z_pods = [[seg_counts.get((tier, tb), 0) for tb in tenures] for tier in tiers]
    z_cts  = [[(cfg.COST_TO_SERVE_MATRIX[("ELE", tier, tb)] * 0.4 +
                cfg.COST_TO_SERVE_MATRIX[("GAS", tier, tb)] * 0.6)
               for tb in tenures] for tier in tiers]

    text_cells = [
        [f"<b>{z_pods[i][j]:.0f}k PODs</b><br>{z_cts[i][j]:.0f} €/yr"
         for j in range(3)] for i in range(3)
    ]

    fig_seg = go.Figure(go.Heatmap(
        z=z_cts, x=tenure_labels, y=tiers,
        text=text_cells, texttemplate="%{text}",
        colorscale=[[0, ENGIE_LIGHT], [0.5, ENGIE_BLUE], [1, ENGIE_DARK]],
        showscale=True,
        colorbar=dict(title="€/POD/yr", thickness=12, len=0.8),
        hovertemplate="Segment: %{y} × %{x}<br>Cost-to-serve: %{z:.0f} €/POD/yr<extra></extra>",
    ))
    fig_seg.update_layout(
        height=260,
        margin=dict(t=10, b=10, l=10, r=60),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(size=13),
    )
    st.plotly_chart(fig_seg, use_container_width=True, key="seg_heatmap")

    # ---- 6. SOURCING COHORT ANALYSIS ----
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### Sourcing pressure by acquisition cohort")
    st.caption("Fixed-price customers (Family A & C) locked their sourcing cost at signature. Cohorts signed during the 2022 crisis carry a heavy sourcing burden — visible here.")

    cohort_src = (
        uni[uni["family"] != "B"]   # exclude indexed (no sourcing risk)
        .groupby("cohort")
        .agg(sourcing_mwh=("sourcing_mwh", "mean"), pods=("sourcing_mwh", "count"))
        .reset_index()
        .sort_values("cohort")
    )
    cohort_src["pods_k"] = cohort_src["pods"] * sf

    ref_sourcing = cfg.SOURCING_COST_PER_MWH  # current price as reference
    ref_blended  = ref_sourcing["ELE"] * 0.4 + ref_sourcing["GAS"] * 0.6

    bar_colors = [
        ENGIE_RED    if v > ref_blended * 1.15 else
        ENGIE_ORANGE if v > ref_blended * 1.0  else
        ENGIE_GREEN
        for v in cohort_src["sourcing_mwh"]
    ]

    fig_cohort = go.Figure()
    fig_cohort.add_trace(go.Bar(
        x=cohort_src["cohort"], y=cohort_src["sourcing_mwh"],
        marker_color=bar_colors,
        text=[f"{v:.0f} €" for v in cohort_src["sourcing_mwh"]],
        textposition="outside", textfont=dict(size=12, color=ENGIE_DARK),
        customdata=cohort_src["pods_k"],
        hovertemplate="<b>%{x}</b><br>Avg sourcing: %{y:.0f} €/MWh<br>Portfolio: %{customdata:.0f}k PODs<extra></extra>",
    ))
    fig_cohort.add_hline(
        y=ref_blended, line=dict(color=ENGIE_DARK, width=1.5, dash="dash"),
        annotation_text=f"Current market ({ref_blended:.0f} €/MWh blended)",
        annotation_position="top right", annotation_font=dict(size=11),
    )
    fig_cohort.update_layout(
        height=300, margin=dict(t=40, b=20, l=10, r=10),
        xaxis=dict(title="Acquisition cohort", tickangle=-30),
        yaxis=dict(title="Avg sourcing cost (€/MWh)", gridcolor="#EBEBEB"),
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig_cohort, use_container_width=True, key="cohort_chart")
    st.caption("Red = sourcing cost above current market → margin pressure until contract renewal. Green = hedged below current → margin advantage.")

    st.info(
        "The backbone knows your portfolio at POD level — tenure, volume profile, product, channel, and upcoming renewals "
        "— and uses this to anticipate decisions before they become urgent."
    )


# ============================================================================
# TAB 4 — RELEASE PROFITABILITY
# ============================================================================

with tab4:
    st.subheader("💡 Pricing a new release — REL-2026-04-A")
    st.caption("Walk in the SPM's shoes. Set up a release, see the economics, decide.")

    st.markdown("##### Release setup")
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        product = st.selectbox("Product", options=list(cfg.PRODUCTS.keys()), index=0, key="rel_product")
    with c2:
        channel = st.selectbox("Channel", options=list(cfg.CHANNELS.keys()), index=2, key="rel_channel")
    with c3:
        commodity = st.selectbox("Commodity", options=["ELE", "GAS"], index=0, key="rel_commodity")
    default_sub = cfg.TARIFFS[commodity][product]["subscription_yearly"]
    default_var = cfg.TARIFFS[commodity][product]["variable_per_mwh"]
    with c4:
        subscription = st.number_input("Subscription €/yr", min_value=0, max_value=500, value=default_sub, step=12, key=f"rel_sub_{product}_{commodity}")
    with c5:
        variable = st.number_input("Variable €/MWh", min_value=0, max_value=400, value=default_var, step=5, key=f"rel_var_{product}_{commodity}")

    target_volume = st.slider("Target volume (PODs)", min_value=500, max_value=10000, value=3200, step=100)

    # ---- Reference scenario (lock & compare) ----
    if "ref_scenario" not in st.session_state:
        st.session_state["ref_scenario"] = None

    col_lock, col_clear = st.columns([1, 5])
    with col_lock:
        if st.button("🔒 Lock as reference", key="btn_lock"):
            st.session_state["ref_scenario"] = {
                "product": product, "channel": channel,
                "commodity": commodity, "subscription": subscription,
                "variable": variable, "target_volume": target_volume,
            }
    with col_clear:
        if st.session_state["ref_scenario"] and st.button("✕ Clear reference", key="btn_clear"):
            st.session_state["ref_scenario"] = None

    deltas = st.session_state["pricing_deltas"].get(product, {})
    comm_lower = commodity.lower()
    delta_sub = deltas.get(f"{comm_lower}_sub", 0)
    delta_var = deltas.get(f"{comm_lower}_var", 0)
    if delta_sub != 0 or delta_var != 0:
        parts = []
        if delta_sub != 0:
            new_sub = cfg.TARIFFS[commodity][product]["subscription_yearly"] + delta_sub
            parts.append(f"Subscription {delta_sub:+.0f} €/yr → **{new_sub} €/yr**")
        if delta_var != 0:
            new_var = cfg.TARIFFS[commodity][product]["variable_per_mwh"] + delta_var
            parts.append(f"Variable {delta_var:+.0f} €/MWh → **{new_var} €/MWh**")
        st.info(f"📊 **Pricing strategy from Portfolio levers active on {product} ({commodity}):** {' · '.join(parts)}")

    st.markdown("<br>", unsafe_allow_html=True)

    pods = simulate_release_pods(
        product=product, channel=channel,
        subscription=subscription, variable_per_mwh=variable,
        target_volume=target_volume, commodity=commodity,
    )

    avg_margin = pods["gross_margin_24m"].mean()
    total_margin = pods["gross_margin_24m"].sum()
    pods_in_loss = (pods["gross_margin_24m"] < 0).sum()
    pct_loss = pods_in_loss / len(pods) * 100
    avg_loss = pods.loc[pods["gross_margin_24m"] < 0, "gross_margin_24m"].mean() if pods_in_loss > 0 else 0

    # ---- Delta vs reference ----
    ref = st.session_state.get("ref_scenario")
    if ref:
        ref_pods = simulate_release_pods(
            product=ref["product"], channel=ref["channel"],
            subscription=ref["subscription"], variable_per_mwh=ref["variable"],
            target_volume=ref["target_volume"], commodity=ref["commodity"],
        )
        ref_avg_margin  = ref_pods["gross_margin_24m"].mean()
        ref_pct_loss    = (ref_pods["gross_margin_24m"] < 0).sum() / len(ref_pods) * 100
        ref_total       = ref_pods["gross_margin_24m"].sum()

        d_margin = avg_margin - ref_avg_margin
        d_loss   = pct_loss  - ref_pct_loss
        d_total  = (total_margin - ref_total) / 1000

        ref_label = f"{ref['product']} · {ref['channel']} · {ref['commodity']}"
        loss_color  = ENGIE_GREEN if d_loss < 0 else ENGIE_RED
        margin_color= ENGIE_GREEN if d_margin > 0 else ENGIE_RED

        st.markdown(f"""
        <div style="background:{ENGIE_DARK}; border-radius:8px; padding:12px 18px; margin-bottom:12px;
                    display:flex; align-items:center; gap:32px; flex-wrap:wrap;">
            <div style="color:{ENGIE_LIGHT}; font-size:12px;">
                vs reference <b style="color:white;">{ref_label}</b>
            </div>
            <div style="text-align:center;">
                <div style="color:{ENGIE_LIGHT}; font-size:11px; text-transform:uppercase; letter-spacing:1px;">PODs in loss</div>
                <div style="color:{'#78BE20' if d_loss < 0 else '#D03F3A'}; font-size:22px; font-weight:700;">
                    {d_loss:+.0f} pts
                </div>
            </div>
            <div style="text-align:center;">
                <div style="color:{ENGIE_LIGHT}; font-size:11px; text-transform:uppercase; letter-spacing:1px;">Avg margin/POD</div>
                <div style="color:{'#78BE20' if d_margin > 0 else '#D03F3A'}; font-size:22px; font-weight:700;">
                    {d_margin:+.0f} €
                </div>
            </div>
            <div style="text-align:center;">
                <div style="color:{ENGIE_LIGHT}; font-size:11px; text-transform:uppercase; letter-spacing:1px;">Total margin 24M</div>
                <div style="color:{'#78BE20' if d_total > 0 else '#D03F3A'}; font-size:22px; font-weight:700;">
                    {d_total:+.0f} k€
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("##### Compare: campaign view (today) vs POD-level view (backbone)")
    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown(f"""
        <div style="background:{ENGIE_LIGHT}; border-radius:6px; padding:8px 12px; margin-bottom:8px;">
            <div style="font-size:16px; font-weight:600; color:{ENGIE_DARK}; letter-spacing:0.3px;">📊 Campaign view <span style="font-weight:400; color:{GREY_TXT};">· what we'd see today</span></div>
        </div>
        """, unsafe_allow_html=True)

        m1, m2, m3 = st.columns(3)
        m1.metric("Avg margin/POD", f"{avg_margin:+.0f} €")
        m2.metric("Total margin 24M", f"{total_margin/1000:.0f} k€")
        decision = "✓ Launch" if avg_margin > 0 else "✗ Reject"
        m3.metric("Decision", decision)

        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=[avg_margin], y=["Average POD"],
            orientation='h', marker=dict(color=ENGIE_BLUE),
        ))
        fig.update_layout(
            height=160, margin=dict(t=20, b=20, l=10, r=10),
            xaxis=dict(title="margin per POD (€)", showgrid=True),
            yaxis=dict(showgrid=False), showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig, use_container_width=True, key="campaign_chart")
        st.caption("Margin distribution assumed homogeneous · the release is profitable on average.")

    with col_right:
        st.markdown(f"""
        <div style="background:{ENGIE_ORANGE_LIGHT}; border-radius:6px; padding:8px 12px; margin-bottom:8px;">
            <div style="font-size:16px; font-weight:600; color:{ENGIE_DARK}; letter-spacing:0.3px;">🔬 POD-level view <span style="font-weight:400; color:{ENGIE_ORANGE};">· what the backbone reveals</span></div>
        </div>
        """, unsafe_allow_html=True)

        m1, m2, m3 = st.columns(3)
        m1.metric("Avg margin/POD", f"{avg_margin:+.0f} €")
        m2.metric("PODs in loss", f"{pct_loss:.0f}%", delta=f"avg {avg_loss:+.0f} €/POD" if pods_in_loss > 0 else None, delta_color="inverse")
        if pct_loss > 25:
            decision = "⚠ Re-target"
        elif pct_loss > 10:
            decision = "→ Adjust"
        else:
            decision = "✓ Launch"
        m3.metric("Decision", decision)

        p95 = float(np.percentile(pods["gross_margin_24m"], 95))
        x_min = float(pods["gross_margin_24m"].min())
        bin_edges = np.linspace(x_min, p95, 16)   # 15 bins
        counts, edges = np.histogram(pods["gross_margin_24m"], bins=bin_edges)
        bin_centers = (edges[:-1] + edges[1:]) / 2
        y_top = int(counts.max())

        bar_colors = [ENGIE_RED if c < 0 else ENGIE_BLUE for c in bin_centers]

        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=bin_centers, y=counts,
            marker=dict(color=bar_colors),
            hovertemplate="margin: %{x:.0f} €<br>%{y} PODs<extra></extra>",
        ))
        fig.add_vline(x=0, line=dict(color=ENGIE_DARK, width=1.5, dash="dash"))
        fig.update_layout(
            height=180, margin=dict(t=20, b=20, l=10, r=10),
            xaxis=dict(title="margin per POD (€)", showgrid=False, range=[x_min, p95]),
            yaxis=dict(title="# PODs", showgrid=True),
            showlegend=False, bargap=0.04,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig, use_container_width=True, key="pod_chart")

        if pct_loss > 0:
            st.caption(f"⚠ {pct_loss:.0f}% of PODs lose money on this release · profitable only because larger consumers compensate.")
        else:
            st.caption("All PODs are profitable on this release.")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### 🎯 SPM actions unlocked by POD-level view")

    a1, a2, a3 = st.columns(3)
    with a1:
        st.markdown(f"""
        <div style="background:{ENGIE_LIGHT}; border-radius:6px; padding:12px; min-height:100px;">
            <div style="font-size:15px; font-weight:600; color:{ENGIE_DARK}; margin-bottom:6px;">→ Re-target the campaign</div>
            <div style="font-size:14px; color:{GREY_TXT}; line-height:1.5;">
            Skip small consumers on this channel. Focus on segments where margin is structurally positive.
            </div>
        </div>
        """, unsafe_allow_html=True)
    with a2:
        st.markdown(f"""
        <div style="background:{ENGIE_LIGHT}; border-radius:6px; padding:12px; min-height:100px;">
            <div style="font-size:15px; font-weight:600; color:{ENGIE_DARK}; margin-bottom:6px;">→ Adjust the variable rate</div>
            <div style="font-size:14px; color:{GREY_TXT}; line-height:1.5;">
            Try variable +8 €/MWh: see how the loss-making tail shifts to profitability.
            </div>
        </div>
        """, unsafe_allow_html=True)
    with a3:
        st.markdown(f"""
        <div style="background:{ENGIE_LIGHT}; border-radius:6px; padding:12px; min-height:100px;">
            <div style="font-size:15px; font-weight:600; color:{ENGIE_DARK}; margin-bottom:6px;">→ Plan the renewal upfront</div>
            <div style="font-size:14px; color:{GREY_TXT}; line-height:1.5;">
            Identify which PODs need a different landing offer at month 12 to recover margin.
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    if pct_loss <= 10:
        st.success(
            f"✅ **Decision: Launch.** The POD-level view confirms the release is broadly profitable "
            f"({pct_loss:.0f}% of PODs in loss). The backbone validates the campaign view — "
            f"proceed with confidence and monitor the loss tail closely."
        )
    elif pct_loss <= 25:
        st.warning(
            f"⚠️ **Decision: Adjust.** The POD-level view reveals **{pct_loss:.0f}% of PODs in loss** "
            f"— the campaign average is misleading. SPM should re-target the offer: raise the variable "
            f"rate, exclude low-consumption segments, or switch channel before launch."
        )
    else:
        st.error(
            f"🚨 **Decision: Re-target.** {pct_loss:.0f}% of PODs lose money on this release. "
            f"Launching as-is would destroy margin — the average profit masks a structural problem. "
            f"The backbone makes this visible before commitment, not after."
        )


# ============================================================================
# TAB 4 — LEVERS
# ============================================================================

_BASELINE_GM = 2_020
_AVG_MONTHS  = 18
_MWH_ELE     = 0.92 * 2.5  + 0.08 * 12
_MWH_GAS     = 0.92 * 14.0 + 0.08 * 60

with tab5:
    st.subheader("📊 SPM levers — what the COMEX can act on")
    st.caption("Adjust pricing per product and channel mix. See the estimated 24-month margin impact.")

    col_left, col_right = st.columns(2)

    # ---- LEFT : Pricing per product ----
    with col_left:
        st.markdown("##### 💰 Pricing adjustments by product")
        st.caption("Edit Δ columns only. Impact calculated on the full portfolio.")

        _pfill = st.session_state.get("_lever_pricing", {})
        pricing_rows = []
        for prod, attrs in cfg.PRODUCTS.items():
            family = {"A": "Fixed", "B": "Indexed", "C": "Premium"}[attrs["family"]]
            te = cfg.TARIFFS["ELE"][prod]
            tg = cfg.TARIFFS["GAS"][prod]
            _es, _ev, _gs, _gv = _pfill.get(prod, (0, 0, 0, 0))
            pricing_rows.append({
                "Product":        prod,
                "Family":         family,
                "Share":          f"{attrs['share']*100:.0f}%",
                "ELE Sub cur.":   te["subscription_yearly"],
                "ELE Sub Δ":      _es,
                "ELE Var cur.":   te["variable_per_mwh"],
                "ELE Var Δ":      _ev,
                "GAS Sub cur.":   tg["subscription_yearly"],
                "GAS Sub Δ":      _gs,
                "GAS Var cur.":   tg["variable_per_mwh"],
                "GAS Var Δ":      _gv,
            })

        edited_pricing = st.data_editor(
            pd.DataFrame(pricing_rows),
            column_config={
                "Product":       st.column_config.TextColumn(disabled=True),
                "Family":        st.column_config.TextColumn(disabled=True),
                "Share":         st.column_config.TextColumn(disabled=True),
                "ELE Sub cur.":  st.column_config.NumberColumn(disabled=True, format="€%.0f"),
                "ELE Sub Δ":     st.column_config.NumberColumn(min_value=-100, max_value=200, step=12, format="%+.0f€"),
                "ELE Var cur.":  st.column_config.NumberColumn(disabled=True, format="€%.0f"),
                "ELE Var Δ":     st.column_config.NumberColumn(min_value=-50, max_value=100, step=5, format="%+.0f€"),
                "GAS Sub cur.":  st.column_config.NumberColumn(disabled=True, format="€%.0f"),
                "GAS Sub Δ":     st.column_config.NumberColumn(min_value=-100, max_value=200, step=12, format="%+.0f€"),
                "GAS Var cur.":  st.column_config.NumberColumn(disabled=True, format="€%.0f"),
                "GAS Var Δ":     st.column_config.NumberColumn(min_value=-50, max_value=100, step=5, format="%+.0f€"),
            },
            hide_index=True,
            use_container_width=True,
            key="pricing_editor",
        )

        # Save deltas and trigger re-injection on next render
        changed = False
        for _, row in edited_pricing.iterrows():
            prod = row["Product"]
            d = {
                "ele_sub": int(row["ELE Sub Δ"]),
                "ele_var": int(row["ELE Var Δ"]),
                "gas_sub": int(row["GAS Sub Δ"]),
                "gas_var": int(row["GAS Var Δ"]),
            }
            if d != st.session_state["pricing_deltas"].get(prod):
                changed = True
            st.session_state["pricing_deltas"][prod] = d
        if changed:
            st.session_state["pricing_deltas_dirty"] = True
            st.rerun()

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("##### 📈 Other levers")
        cs1, cs2 = st.columns(2)
        with cs1:
            acquisition_pct = st.slider(
                "Acquisition rate", 0.5, 2.0,
                float(cfg.MONTHLY_ACQUISITION_RATE * 100), 0.1,
                format="%.1f%%/mo", key="lev_acq",
            )
        with cs2:
            renewal_uplift = st.slider(
                "Renewal uplift", -10, 15, 0, 1,
                format="%+d pts", key="lev_ren",
            )

    # ---- RIGHT : Channel mix + Product mix ----
    with col_right:
        st.markdown("##### 📣 Channel mix — target allocation")
        st.caption("Redistribute acquisition across channels. Must sum to 100%.")

        _cfill = st.session_state.get("_lever_channel", {})
        channel_rows = []
        for ch, attrs in cfg.CHANNELS.items():
            channel_rows.append({
                "Channel":    ch,
                "CAC €/POD":  attrs["cac"],
                "Churn 24m":  f"{attrs['churn_24m']*100:.0f}%",
                "Current %":  int(attrs["share"] * 100),
                "Target %":   _cfill.get(ch, int(attrs["share"] * 100)),
            })

        edited_channels = st.data_editor(
            pd.DataFrame(channel_rows),
            column_config={
                "Channel":   st.column_config.TextColumn(disabled=True),
                "CAC €/POD": st.column_config.NumberColumn(disabled=True, format="€%.0f"),
                "Churn 24m": st.column_config.TextColumn(disabled=True),
                "Current %": st.column_config.NumberColumn(disabled=True, format="%.0f%%"),
                "Target %":  st.column_config.NumberColumn(min_value=0, max_value=100,
                             step=5, format="%.0f%%"),
            },
            hide_index=True,
            use_container_width=True,
            key="channel_editor",
        )

        target_sum = int(edited_channels["Target %"].sum())
        if target_sum != 100:
            st.error(f"⚠ Sum = {target_sum}% — must equal 100% (off by {target_sum-100:+d}%)")
            channel_ok = False
        else:
            st.success("✓ Channel mix sums to 100%")
            channel_ok = True

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("##### 📦 Product mix — target allocation")
        st.caption("Redistribute portfolio across products. Must sum to 100%.")

        _pmfill = st.session_state.get("_lever_product", {})
        product_mix_rows = []
        for prod, attrs in cfg.PRODUCTS.items():
            family_label = {"A": "Fixed", "B": "Indexed", "C": "Premium"}[attrs["family"]]
            product_mix_rows.append({
                "Product":   prod,
                "Family":    family_label,
                "Current %": int(attrs["share"] * 100),
                "Target %":  _pmfill.get(prod, int(attrs["share"] * 100)),
            })

        edited_products = st.data_editor(
            pd.DataFrame(product_mix_rows),
            column_config={
                "Product":   st.column_config.TextColumn(disabled=True),
                "Family":    st.column_config.TextColumn(disabled=True),
                "Current %": st.column_config.NumberColumn(disabled=True, format="%.0f%%"),
                "Target %":  st.column_config.NumberColumn(min_value=0, max_value=100, step=5, format="%.0f%%"),
            },
            hide_index=True,
            use_container_width=True,
            key="product_mix_editor",
        )

        product_sum = int(edited_products["Target %"].sum())
        if product_sum != 100:
            st.error(f"⚠ Sum = {product_sum}% — must equal 100% (off by {product_sum-100:+d}%)")
            product_ok = False
        else:
            st.success("✓ Product mix sums to 100%")
            product_ok = True

    # ---- CALCULATIONS ----
    st.divider()

    # Pricing impact
    pricing_impact_m = 0.0
    for _, row in edited_pricing.iterrows():
        prod   = row["Product"]
        share  = cfg.PRODUCTS[prod]["share"]
        n_pods = cfg.FULL_PORTFOLIO_SIZE * share
        impact_ele = (
            float(row["ELE Sub Δ"]) / 12 * _AVG_MONTHS
            + float(row["ELE Var Δ"]) * _MWH_ELE / 12 * _AVG_MONTHS
        ) * n_pods * 0.4
        impact_gas = (
            float(row["GAS Sub Δ"]) / 12 * _AVG_MONTHS
            + float(row["GAS Var Δ"]) * _MWH_GAS / 12 * _AVG_MONTHS
        ) * n_pods * 0.6
        pricing_impact_m += (impact_ele + impact_gas) / 1e6

    # Channel impact
    chs = list(cfg.CHANNELS.keys())
    old_cac   = sum(cfg.CHANNELS[c]["cac"]       * cfg.CHANNELS[c]["share"] for c in chs)
    old_churn = sum(cfg.CHANNELS[c]["churn_24m"] * cfg.CHANNELS[c]["share"] for c in chs)

    if channel_ok:
        new_cac, new_churn = 0.0, 0.0
        for _, row in edited_channels.iterrows():
            ch    = row["Channel"]
            share = row["Target %"] / 100
            new_cac   += cfg.CHANNELS[ch]["cac"]       * share
            new_churn += cfg.CHANNELS[ch]["churn_24m"] * share
        new_pods_24m     = cfg.FULL_PORTFOLIO_SIZE * cfg.MONTHLY_ACQUISITION_RATE * 24
        cac_impact_m     = (old_cac - new_cac)   * new_pods_24m / 1e6
        quality_impact_m = (old_churn - new_churn) * new_pods_24m * 500 / 1e6
        channel_impact_m = cac_impact_m + quality_impact_m
    else:
        channel_impact_m = 0.0

    # Acquisition impact
    delta_acq    = (acquisition_pct / 100) - cfg.MONTHLY_ACQUISITION_RATE
    acq_impact_m = delta_acq * cfg.FULL_PORTFOLIO_SIZE * 24 * 80 / 1e6

    # Renewal impact
    renewal_impact_m = (renewal_uplift / 100) * cfg.FULL_PORTFOLIO_SIZE * 0.15 * 50 / 1e6

    # Product mix impact
    if product_ok:
        old_rev, new_rev = 0.0, 0.0
        for _, row in edited_products.iterrows():
            prod = row["Product"]
            te = cfg.TARIFFS["ELE"][prod]
            tg = cfg.TARIFFS["GAS"][prod]
            blended_rev = (0.4 * (te["subscription_yearly"] + te["variable_per_mwh"] * _MWH_ELE)
                         + 0.6 * (tg["subscription_yearly"] + tg["variable_per_mwh"] * _MWH_GAS))
            old_rev += cfg.PRODUCTS[prod]["share"] * blended_rev
            new_rev += (row["Target %"] / 100) * blended_rev
        product_mix_impact_m = (new_rev - old_rev) * cfg.FULL_PORTFOLIO_SIZE * _AVG_MONTHS / 12 / 1e6
    else:
        product_mix_impact_m = 0.0

    new_gm      = _BASELINE_GM + pricing_impact_m + product_mix_impact_m + channel_impact_m + acq_impact_m + renewal_impact_m
    total_delta = new_gm - _BASELINE_GM

    # KPIs
    c1, c2, c3 = st.columns(3)
    c1.metric("Baseline 24M", f"{_BASELINE_GM} M€", delta="reference", delta_color="off")
    c2.metric("New scenario",  f"{new_gm:.0f} M€",  delta=f"{total_delta:+.0f} M€")
    c3.metric("Relative impact", f"{total_delta / _BASELINE_GM * 100:+.1f}%", delta_color="off")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### Contribution per lever (M€)")

    _labels = ["Baseline", "Pricing", "Product mix", "Channel mix", "Acquisition", "Renewal", "Total"]
    _values = [_BASELINE_GM, pricing_impact_m, product_mix_impact_m, channel_impact_m, acq_impact_m, renewal_impact_m, new_gm]
    _texts  = [
        f"<b>{_BASELINE_GM:,.0f} M€</b>",
        f"<b>{pricing_impact_m:+.1f} M€</b>",
        f"<b>{product_mix_impact_m:+.1f} M€</b>" if product_ok else "<b>?</b>",
        f"<b>{channel_impact_m:+.1f} M€</b>"     if channel_ok else "<b>?</b>",
        f"<b>{acq_impact_m:+.1f} M€</b>",
        f"<b>{renewal_impact_m:+.1f} M€</b>",
        f"<b>{new_gm:,.0f} M€</b>",
    ]

    fig = go.Figure(go.Waterfall(
        orientation="v",
        measure=["absolute", "relative", "relative", "relative", "relative", "relative", "total"],
        x=_labels,
        y=_values,
        text=_texts,
        textposition="outside",
        textfont=dict(size=15, color=ENGIE_DARK),
        connector={"line": {"color": GREY_TXT, "width": 1.5, "dash": "dot"}},
        decreasing={"marker": {"color": ENGIE_RED,   "line": {"color": ENGIE_RED,   "width": 1}}},
        increasing={"marker": {"color": ENGIE_GREEN, "line": {"color": ENGIE_GREEN, "width": 1}}},
        totals=    {"marker": {"color": ENGIE_DARK,  "line": {"color": ENGIE_DARK,  "width": 1}}},
        width=0.5,
    ))
    fig.update_layout(
        height=480,
        margin=dict(t=60, b=20, l=20, r=20),
        yaxis=dict(
            title="Gross margin (M€)",
            tickformat=",.0f",
            gridcolor="#E8E8E8",
            range=[_BASELINE_GM * 0.97, max(_BASELINE_GM, new_gm) * 1.06],
        ),
        xaxis=dict(tickfont=dict(size=14, color=ENGIE_DARK)),
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FAFAFA",
    )

    # Total delta annotation at top
    arrow_color = ENGIE_GREEN if total_delta >= 0 else ENGIE_RED
    fig.add_annotation(
        x="Total", y=new_gm,
        text=f"{'▲' if total_delta >= 0 else '▼'} {total_delta:+.0f} M€ vs baseline",
        showarrow=False, yshift=36,
        font=dict(size=14, color=arrow_color, family="Arial Black"),
    )

    st.plotly_chart(fig, use_container_width=True, key="levers_waterfall")

    if not channel_ok:
        st.warning("Channel mix impact not calculated until sum = 100%.")
    if not product_ok:
        st.warning("Product mix impact not calculated until sum = 100%.")

    st.success(
        "**Note:** pricing impacts are calculated from real portfolio composition "
        "(product shares, commodity mix, segment consumption). Channel impacts combine "
        "CAC savings and retention quality improvement on new acquisitions."
    )


# ============================================================================
# TAB 6 — FORECAST TRACKING
# ============================================================================

with tab6:
    st.subheader("🔁 What changes when you have the backbone?")
    st.caption("Two forecasts of the same portfolio — same period, same data. Only the model changes.")

    months_labels, without_bb, with_bb, gap_m24, gap_cumul, naive_pct, granular_pct = compute_forecast_metrics()

    c1, c2, c3 = st.columns(3)
    c1.metric(
        "Portfolio retained at M+24 — without backbone",
        f"{naive_pct:.0f}%",
        delta=f"Naive 2%/month → {without_bb[-1]:.0f} M€/month at M+24",
        delta_color="off",
    )
    c2.metric(
        "Portfolio retained at M+24 — with backbone",
        f"{granular_pct:.0f}%",
        delta=f"Real churn → {with_bb[-1]:.0f} M€/month at M+24",
        delta_color="off",
    )
    c3.metric(
        "Overestimation at M+24",
        f"+{gap_m24:,.0f} M€/month",
        delta=f"+{gap_cumul:,.0f} M€ cumulated over 24 months",
        delta_color="inverse",
    )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### 24-month gross margin forecast — same portfolio, two models")
    st.caption(f"Starting May 2026 · Without backbone: flat 2%/month churn for everyone. With backbone: real churn per channel (D2D 89% over 24m, Web 51%…). The curves start together and diverge as churn compounds.")

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=months_labels, y=without_bb,
        name="Without backbone — naive 2%/month",
        line=dict(color=ENGIE_RED, width=2.5, dash="dash"),
        mode="lines",
        hovertemplate="%{x}: %{y:.1f} M€<extra>Without backbone</extra>",
    ))

    fig.add_trace(go.Scatter(
        x=months_labels, y=with_bb,
        name="With backbone — real channel churn",
        line=dict(color=ENGIE_BLUE, width=3),
        mode="lines",
        hovertemplate="%{x}: %{y:.1f} M€<extra>With backbone</extra>",
    ))

    # Shaded gap area
    fig.add_trace(go.Scatter(
        x=months_labels + months_labels[::-1],
        y=without_bb + with_bb[::-1],
        fill="toself", fillcolor="rgba(208,63,58,0.10)",
        line=dict(color="rgba(0,0,0,0)"),
        hoverinfo="skip", showlegend=False,
    ))

    # Annotation at M+24
    fig.add_annotation(
        x=months_labels[-1],
        y=(without_bb[-1] + with_bb[-1]) / 2,
        text=f"<b>+{gap_m24:,.0f} M€/month</b><br>overestimated",
        showarrow=True, arrowhead=2, ax=-70, ay=0,
        font=dict(size=13, color=ENGIE_RED),
        arrowcolor=ENGIE_RED, bgcolor="white",
        bordercolor=ENGIE_RED, borderwidth=1,
    )

    fig.update_layout(
        height=420,
        margin=dict(t=30, b=20, l=20, r=20),
        yaxis=dict(title="Gross margin (M€)", gridcolor="#EBEBEB",
                   range=[min(with_bb) * 0.88, max(without_bb) * 1.04]),
        xaxis=dict(showgrid=False),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True, key="closed_loop_chart")

    st.markdown("<br>", unsafe_allow_html=True)

    col_without, col_with = st.columns(2)

    with col_without:
        st.markdown(f"""
        <div style="background:{ENGIE_RED_LIGHT}; border-radius:8px; padding:14px; min-height:180px;">
            <div style="font-size:13px; color:{ENGIE_RED}; font-weight:600; margin-bottom:8px;">Without backbone</div>
            <div style="font-size:15px; line-height:1.6; color:{ENGIE_DARK}; margin-bottom:10px;">
                Flat 2%/month — D2D, Web, I2S all treated the same.<br>Real weighted churn is ~4.6%/month.
            </div>
            <div style="font-size:13px; color:{ENGIE_RED}; line-height:1.6;">
                → At M+24: {naive_pct:.0f}% of portfolio still active<br>
                → Budget overestimated by <b>+{gap_cumul:,.0f} M€</b> over 24 months<br>
                → Finance &amp; Sourcing: decisions made on a fiction
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_with:
        st.markdown(f"""
        <div style="background:{ENGIE_GREEN_LIGHT}; border-radius:8px; padding:14px; min-height:180px;">
            <div style="font-size:13px; color:{ENGIE_GREEN}; font-weight:600; margin-bottom:8px;">With backbone</div>
            <div style="font-size:15px; line-height:1.6; color:{ENGIE_DARK}; margin-bottom:10px;">
                Real churn per channel — D2D 89%, Web 51% over 24m.<br>Steeper decline, but an honest one.
            </div>
            <div style="font-size:13px; color:{ENGIE_DARK}; line-height:1.6;">
                → At M+24: {granular_pct:.0f}% of portfolio still active<br>
                → Realistic budget — no year-end surprise<br>
                → Sourcing hedges actual volumes, not assumed ones
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.success(
        "**Note:** the gap between the two curves is not a forecast error — "
        "it is the structural blind spot of managing a portfolio with averages. "
        "The backbone removes it."
    )


# ============================================================================
# FOOTER
# ============================================================================

st.markdown("---")
st.caption(
    f"Demo prototype · 100% synthetic data · {cfg.COUNTRY} (anonymised, "
    f"representative European retail energy market) · scope: 6 countries"
)
