"""Look & feel for the dashboard: CSS, KPI cards, hero banner and Plotly theme."""

import plotly.graph_objects as go
import streamlit as st

PALETTE = ["#4F46E5", "#06B6D4", "#F59E0B", "#10B981", "#EC4899", "#8B5CF6"]
POSITIVE = "#10B981"
NEGATIVE = "#EF4444"

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, .stApp, [class*="st-"] { font-family: 'Inter', sans-serif; }
.stApp { background: #F4F6FB; }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1400px; }

/* ---------- Hero banner ---------- */
.hero {
    background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 55%, #06B6D4 100%);
    border-radius: 22px; padding: 28px 34px; margin-bottom: 22px; color: #fff;
    box-shadow: 0 12px 30px rgba(79, 70, 229, .28);
}
.hero h1 { margin: 0; font-size: 2.1rem; font-weight: 800; color: #fff; letter-spacing: -.02em; }
.hero p  { margin: 6px 0 14px; opacity: .92; font-size: 1rem; }
.hero .chip {
    display: inline-block; background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.25);
    padding: 4px 14px; border-radius: 999px; font-size: .8rem; font-weight: 500; margin-right: 8px;
}

/* ---------- KPI cards ---------- */
.kpi {
    background: #fff; border-radius: 16px; padding: 16px 20px; margin-bottom: 14px;
    border-left: 5px solid var(--accent);
    box-shadow: 0 1px 3px rgba(16,24,40,.06), 0 6px 16px rgba(16,24,40,.05);
    transition: transform .15s ease, box-shadow .15s ease;
}
.kpi:hover { transform: translateY(-3px); box-shadow: 0 10px 24px rgba(16,24,40,.12); }
.kpi .icon {
    float: right; width: 42px; height: 42px; border-radius: 12px; font-size: 1.3rem;
    display: flex; align-items: center; justify-content: center;
    background: color-mix(in srgb, var(--accent) 14%, white);
}
.kpi .label { font-size: .72rem; text-transform: uppercase; letter-spacing: .07em; color: #6B7280; font-weight: 600; }
.kpi .value { font-size: 1.75rem; font-weight: 800; color: #111827; line-height: 1.25; margin-top: 2px; }
.kpi .delta { font-size: .78rem; font-weight: 600; margin-top: 2px; }
.kpi .delta.up { color: #059669; }
.kpi .delta.down { color: #DC2626; }
.kpi .delta.flat { color: #9CA3AF; }

/* ---------- Chart cards (st.container with key "card_*") ---------- */
[class*="st-key-card"] {
    background: #fff; border-radius: 16px; padding: 18px 22px 10px; margin-bottom: 18px;
    box-shadow: 0 1px 3px rgba(16,24,40,.06), 0 6px 16px rgba(16,24,40,.05);
}
.sec-title { font-size: 1.05rem; font-weight: 700; color: #111827; margin: 0; }
.sec-sub   { font-size: .82rem; color: #6B7280; margin: 2px 0 6px; }

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"] { gap: 8px; border-bottom: none; margin-bottom: 10px; }
.stTabs [data-baseweb="tab"] {
    background: #fff; border-radius: 12px; padding: 8px 20px; height: auto;
    box-shadow: 0 1px 2px rgba(16,24,40,.06);
}
.stTabs [data-baseweb="tab"] p { font-weight: 600; font-size: .92rem; color: #374151; }
.stTabs [aria-selected="true"] { background: #4F46E5; }
.stTabs [aria-selected="true"] p { color: #fff; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] { background: #fff; border-right: 1px solid #E5E7EB; }
.side-brand { font-size: 1.15rem; font-weight: 800; color: #4F46E5; margin-bottom: 2px; }
.side-sub { font-size: .8rem; color: #6B7280; margin-bottom: 14px; }
section[data-testid="stSidebar"] .stButton > button { width: 100%; border-radius: 10px; font-weight: 600; }

/* ---------- Misc ---------- */
.stDownloadButton > button {
    background: #4F46E5; color: #fff; border: none; border-radius: 10px; font-weight: 600; padding: 8px 18px;
}
.stDownloadButton > button:hover { background: #4338CA; color: #fff; }
[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; }
</style>
"""


def inject_css() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def hero(title: str, subtitle: str, chips: list[str]) -> None:
    chip_html = "".join(f'<span class="chip">{c}</span>' for c in chips)
    st.markdown(
        f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p>{chip_html}</div>',
        unsafe_allow_html=True,
    )


def kpi_card(label: str, value: str, icon: str, accent: str, delta: float | None = None) -> None:
    """Render one KPI card. `delta` is a percentage change (or None)."""
    if delta is None:
        delta_html = ""
    else:
        cls = "up" if delta > 0 else "down" if delta < 0 else "flat"
        arrow = "▲" if delta > 0 else "▼" if delta < 0 else "●"
        delta_html = f'<div class="delta {cls}">{arrow} {abs(delta):.1f}% vs prev. month</div>'
    st.markdown(
        f'<div class="kpi" style="--accent:{accent}"><div class="icon">{icon}</div>'
        f'<div class="label">{label}</div><div class="value">{value}</div>{delta_html}</div>',
        unsafe_allow_html=True,
    )


def card(name: str):
    """White rounded container. Use as: with card('x'): ..."""
    return st.container(key=f"card_{name}")


def section(title: str, subtitle: str = "") -> None:
    sub = f'<p class="sec-sub">{subtitle}</p>' if subtitle else ""
    st.markdown(f'<p class="sec-title">{title}</p>{sub}', unsafe_allow_html=True)


def style_fig(fig: go.Figure, height: int = 360, legend: bool = False) -> go.Figure:
    """Apply the shared chart theme."""
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=10, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=12, color="#374151"),
        colorway=PALETTE,
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title=None),
        hoverlabel=dict(bgcolor="#111827", font_color="#fff", font_size=12, bordercolor="#111827"),
        title=None,
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor="#E5E7EB", title_font_size=11)
    fig.update_yaxes(gridcolor="#EEF0F4", zeroline=False, title_font_size=11)
    return fig


def money(value: float) -> str:
    """Compact currency: $2.33M, $292K, $850."""
    sign = "-" if value < 0 else ""
    v = abs(value)
    if v >= 1_000_000:
        return f"{sign}${v / 1_000_000:.2f}M"
    if v >= 1_000:
        return f"{sign}${v / 1_000:.1f}K"
    return f"{sign}${v:,.0f}"
