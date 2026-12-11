"""Tema visual y componentes de interfaz reutilizables."""

from __future__ import annotations

import html

import streamlit as st

from simulation.components import get_component
from utils.configuration import APP_NAME, APP_TAGLINE, DISCLAIMER

PLOTLY_CONFIG = {
    "displaylogo": False,
    "modeBarButtonsToRemove": [
        "lasso2d",
        "select2d",
        "autoScale2d",
        "toggleSpikelines",
    ],
    "responsive": True,
}

_CSS = """
<style>
:root {
    --oro-bg: #060a12;
    --oro-panel: #0d1424;
    --oro-panel-alt: #111a2d;
    --oro-border: #1c2a44;
    --oro-text: #e2e8f0;
    --oro-muted: #8ea0bd;
    --oro-cyan: #22d3ee;
    --oro-blue: #3b82f6;
    --oro-amber: #f59e0b;
    --oro-red: #f87171;
    --oro-green: #34d399;
}

html, body, [class*="css"] {
    font-family: "Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif;
}

.stApp {
    background:
        radial-gradient(1100px 600px at 12% -8%, rgba(34, 211, 238, 0.08), transparent 60%),
        radial-gradient(1000px 620px at 92% 0%, rgba(59, 130, 246, 0.10), transparent 55%),
        linear-gradient(180deg, #060a12 0%, #070d18 55%, #060a12 100%);
}

[data-testid="stHeader"] {
    background: rgba(6, 10, 18, 0.55);
    backdrop-filter: blur(8px);
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #080e19 0%, #070c16 100%);
    border-right: 1px solid #16233a;
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.1rem;
}

[data-testid="stSidebar"] .block-container {
    padding-top: 0.6rem;
}

#MainMenu, footer {
    visibility: hidden;
}

.block-container {
    max-width: 1480px;
    padding-top: 2.1rem;
    padding-bottom: 3rem;
}

h1, h2, h3, h4 {
    letter-spacing: -0.02em;
    color: #f1f5f9;
}

p, li, label, span {
    color: #cbd5e1;
}

a { color: #22d3ee; }

/* ---------------- Sidebar brand ---------------- */
.oro-brand {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.2rem 0.1rem 1.1rem 0.1rem;
    border-bottom: 1px solid #16233a;
    margin-bottom: 1rem;
}

.oro-brand-mark {
    width: 44px;
    height: 44px;
    border-radius: 13px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 22px;
    color: #06131c;
    font-weight: 800;
    background: linear-gradient(135deg, #22d3ee 0%, #3b82f6 100%);
    box-shadow: 0 0 24px rgba(34, 211, 238, 0.35);
}

.oro-brand-title {
    font-size: 1.02rem;
    font-weight: 800;
    letter-spacing: 0.14em;
    color: #f8fafc;
    line-height: 1.1;
}

.oro-brand-sub {
    font-size: 0.66rem;
    letter-spacing: 0.30em;
    color: #22d3ee;
    font-weight: 600;
    margin-top: 0.15rem;
}

.oro-side-label {
    font-size: 0.62rem;
    letter-spacing: 0.20em;
    text-transform: uppercase;
    color: #6b7f9e;
    margin: 0.4rem 0 0.45rem 0.1rem;
    font-weight: 600;
}

.oro-side-status {
    margin-top: 1.2rem;
    padding: 0.85rem 0.9rem;
    border: 1px solid #1a2840;
    border-radius: 12px;
    background: linear-gradient(180deg, rgba(17, 26, 45, 0.9), rgba(10, 16, 28, 0.9));
}

.oro-side-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.74rem;
    color: #8ea0bd;
    margin-bottom: 0.38rem;
}

.oro-side-row:last-child { margin-bottom: 0; }

.oro-side-row strong {
    color: #e2e8f0;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
}

.oro-side-clock {
    font-size: 1.45rem;
    font-weight: 700;
    color: #22d3ee;
    font-variant-numeric: tabular-nums;
    letter-spacing: 0.04em;
    margin-bottom: 0.6rem;
}

.oro-side-note {
    font-size: 0.68rem;
    line-height: 1.45;
    color: #6b7f9e;
    margin-top: 0.9rem;
    padding-top: 0.8rem;
    border-top: 1px dashed #1a2840;
}

/* ---------------- Page header ---------------- */
.oro-header {
    margin-bottom: 1.4rem;
}

.oro-eyebrow {
    font-size: 0.66rem;
    letter-spacing: 0.24em;
    text-transform: uppercase;
    color: #22d3ee;
    font-weight: 700;
    margin-bottom: 0.45rem;
}

.oro-header h1 {
    font-size: clamp(1.6rem, 2.4vw, 2.15rem);
    margin: 0 0 0.35rem 0;
    font-weight: 700;
}

.oro-header p {
    margin: 0;
    color: #8ea0bd;
    font-size: 0.88rem;
    max-width: 880px;
}

/* ---------------- KPI cards ---------------- */
.oro-kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 0.8rem;
    margin-bottom: 1.1rem;
}

.oro-kpi {
    border: 1px solid #1a2840;
    border-radius: 14px;
    background: linear-gradient(165deg, rgba(17, 26, 45, 0.92), rgba(9, 15, 26, 0.92));
    padding: 0.9rem 1rem;
    position: relative;
    overflow: hidden;
}

.oro-kpi::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, rgba(34, 211, 238, 0.6), transparent);
}

.oro-kpi.blue::before { background: linear-gradient(90deg, transparent, rgba(59, 130, 246, 0.65), transparent); }
.oro-kpi.amber::before { background: linear-gradient(90deg, transparent, rgba(245, 158, 11, 0.6), transparent); }
.oro-kpi.grey::before { background: linear-gradient(90deg, transparent, rgba(148, 163, 184, 0.45), transparent); }

.oro-kpi-label {
    font-size: 0.66rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #7b8fae;
    font-weight: 600;
    margin-bottom: 0.35rem;
}

.oro-kpi-value {
    font-size: 1.45rem;
    font-weight: 700;
    color: #f1f5f9;
    font-variant-numeric: tabular-nums;
    line-height: 1.15;
}

.oro-kpi-value span {
    font-size: 0.72rem;
    color: #8ea0bd;
    font-weight: 500;
    margin-left: 0.25rem;
}

.oro-kpi-sub {
    font-size: 0.7rem;
    color: #6b7f9e;
    margin-top: 0.3rem;
    line-height: 1.35;
}

/* ---------------- Chamber cards ---------------- */
.oro-chamber {
    border: 1px solid #1a2840;
    border-radius: 16px;
    padding: 1rem 1.05rem 0.95rem 1.05rem;
    background:
        radial-gradient(600px 200px at 0% 0%, rgba(34, 211, 238, 0.07), transparent 65%),
        linear-gradient(165deg, rgba(15, 23, 40, 0.96), rgba(8, 13, 24, 0.96));
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.03);
    height: 100%;
}

.oro-chamber.c2 {
    background:
        radial-gradient(600px 200px at 0% 0%, rgba(59, 130, 246, 0.10), transparent 65%),
        linear-gradient(165deg, rgba(15, 23, 40, 0.96), rgba(8, 13, 24, 0.96));
}

.oro-chamber-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.7rem;
}

.oro-chamber-id {
    font-size: 0.7rem;
    letter-spacing: 0.18em;
    font-weight: 700;
    color: #cbd5e1;
    display: flex;
    align-items: center;
    gap: 0.45rem;
}

.oro-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #22d3ee;
    box-shadow: 0 0 10px rgba(34, 211, 238, 0.7);
}

.oro-chamber.c2 .oro-dot {
    background: #3b82f6;
    box-shadow: 0 0 10px rgba(59, 130, 246, 0.8);
}

.oro-status {
    font-size: 0.58rem;
    letter-spacing: 0.14em;
    font-weight: 700;
    padding: 0.24rem 0.5rem;
    border-radius: 999px;
    border: 1px solid #243652;
    color: #8ea0bd;
    background: rgba(15, 23, 40, 0.8);
}

.oro-status.running {
    color: #34d399;
    border-color: rgba(52, 211, 153, 0.35);
    background: rgba(52, 211, 153, 0.08);
}

.oro-status.paused {
    color: #f59e0b;
    border-color: rgba(245, 158, 11, 0.35);
    background: rgba(245, 158, 11, 0.08);
}

.oro-o2 {
    display: flex;
    align-items: baseline;
    gap: 0.45rem;
    margin-bottom: 0.55rem;
}

.oro-o2-value {
    font-size: 2.15rem;
    font-weight: 700;
    color: #f8fafc;
    font-variant-numeric: tabular-nums;
    line-height: 1;
}

.oro-chamber.c1 .oro-o2-value { text-shadow: 0 0 26px rgba(34, 211, 238, 0.22); }
.oro-chamber.c2 .oro-o2-value { text-shadow: 0 0 26px rgba(59, 130, 246, 0.28); }

.oro-o2-unit {
    font-size: 0.72rem;
    color: #8ea0bd;
}

.oro-bar {
    height: 5px;
    border-radius: 999px;
    background: #152138;
    overflow: hidden;
    margin-bottom: 0.9rem;
}

.oro-bar span {
    display: block;
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #22d3ee, #3b82f6);
    transition: width 0.5s ease;
}

.oro-bar span.low { background: linear-gradient(90deg, #f59e0b, #f87171); }

.oro-chamber-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.55rem 0.8rem;
    margin-bottom: 0.8rem;
}

.oro-chamber-grid div {
    display: flex;
    flex-direction: column;
    gap: 0.12rem;
}

.oro-chamber-grid span {
    font-size: 0.6rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #6b7f9e;
}

.oro-chamber-grid strong {
    font-size: 0.82rem;
    color: #dbe4f0;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
}

.oro-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 0.3rem;
    min-height: 1.35rem;
}

.oro-chip {
    font-size: 0.6rem;
    padding: 0.18rem 0.45rem;
    border-radius: 999px;
    border: 1px solid #243652;
    color: #b6c4d8;
    background: rgba(17, 26, 45, 0.8);
    display: inline-flex;
    align-items: center;
    gap: 0.28rem;
}

.oro-chip i {
    width: 5px;
    height: 5px;
    border-radius: 50%;
    background: #22d3ee;
    display: inline-block;
}

.oro-empty {
    font-size: 0.66rem;
    color: #55688a;
    font-style: italic;
}

/* ---------------- Misc ---------------- */
.oro-section-title {
    font-size: 0.72rem;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: #7b8fae;
    font-weight: 700;
    margin: 0.4rem 0 0.6rem 0;
}

.oro-note {
    border-left: 2px solid #22d3ee;
    background: rgba(34, 211, 238, 0.05);
    padding: 0.65rem 0.85rem;
    border-radius: 0 10px 10px 0;
    font-size: 0.76rem;
    color: #9fb2cc;
    line-height: 1.5;
    margin: 0.4rem 0 1rem 0;
}

.oro-note.amber {
    border-left-color: #f59e0b;
    background: rgba(245, 158, 11, 0.06);
}

.oro-model-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
    gap: 0.7rem;
}

.oro-model-card {
    border: 1px solid #1a2840;
    border-radius: 12px;
    padding: 0.8rem 0.9rem;
    background: rgba(13, 20, 36, 0.7);
}

.oro-model-card h4 {
    margin: 0 0 0.35rem 0;
    font-size: 0.8rem;
    color: #dbe4f0;
}

.oro-model-card p {
    margin: 0;
    font-size: 0.72rem;
    color: #7b8fae;
    line-height: 1.5;
}

.oro-event-row {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    padding: 0.38rem 0;
    border-bottom: 1px dashed #16233a;
    font-size: 0.76rem;
}

.oro-event-row:last-child { border-bottom: none; }

.oro-event-time {
    font-family: "Cascadia Code", "Consolas", monospace;
    color: #22d3ee;
    font-size: 0.72rem;
    min-width: 3.3rem;
}

.oro-event-chamber {
    font-size: 0.62rem;
    color: #8ea0bd;
    border: 1px solid #243652;
    border-radius: 999px;
    padding: 0.08rem 0.38rem;
}

/* ---------------- Streamlit widgets ---------------- */
.stButton > button {
    border-radius: 10px;
    border: 1px solid #243652;
    background: #111a2d;
    color: #dbe4f0;
    font-weight: 600;
    font-size: 0.82rem;
    transition: all 0.16s ease;
}

.stButton > button:hover {
    border-color: #22d3ee;
    color: #22d3ee;
    background: rgba(34, 211, 238, 0.07);
}

.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #0e7490 0%, #1d4ed8 100%);
    border: 1px solid rgba(34, 211, 238, 0.5);
    color: #f0fdff;
    box-shadow: 0 6px 20px rgba(34, 211, 238, 0.14);
}

.stButton > button[kind="primary"]:hover {
    border-color: #67e8f9;
    box-shadow: 0 8px 26px rgba(34, 211, 238, 0.24);
}

[data-testid="stMetric"] {
    background: rgba(15, 23, 40, 0.7);
    border: 1px solid #1a2840;
    border-radius: 12px;
    padding: 0.7rem 0.85rem;
}

[data-testid="stMetricLabel"] p {
    font-size: 0.68rem !important;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #7b8fae !important;
}

[data-testid="stMetricValue"] {
    color: #f1f5f9;
    font-size: 1.3rem;
}

div[data-testid="stExpander"] {
    border: 1px solid #1a2840;
    border-radius: 12px;
    background: rgba(13, 20, 36, 0.55);
}

div[data-baseweb="tab-list"] {
    gap: 0.4rem;
    background: transparent;
    border-bottom: 1px solid #1a2840;
}

button[data-baseweb="tab"] {
    font-size: 0.78rem;
    color: #8ea0bd;
    background: transparent;
    border-radius: 8px 8px 0 0;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: #22d3ee;
}

[data-testid="stDataFrame"] {
    border: 1px solid #1a2840;
    border-radius: 10px;
    overflow: hidden;
}

[data-testid="stSidebar"] .stRadio label {
    font-size: 0.84rem;
    padding: 0.18rem 0;
    color: #b6c4d8;
}

[data-testid="stSidebar"] .stRadio [data-baseweb="radio"] div:first-child {
    border-color: #2a3d5c;
}

.oro-stage-wrap {
    border: 1px solid #1a2840;
    border-radius: 14px;
    padding: 0.75rem 0.9rem;
    background: linear-gradient(180deg, rgba(13, 20, 36, 0.9), rgba(8, 13, 24, 0.9));
    margin-bottom: 1rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    flex-wrap: wrap;
}

.oro-clock {
    font-family: "Cascadia Code", "Consolas", monospace;
    font-size: 2rem;
    font-weight: 700;
    color: #22d3ee;
    letter-spacing: 0.06em;
    line-height: 1;
    text-shadow: 0 0 22px rgba(34, 211, 238, 0.25);
}

.oro-clock-sub {
    font-size: 0.66rem;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: #6b7f9e;
    margin-bottom: 0.35rem;
}

.oro-live-dot {
    display: inline-block;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #34d399;
    margin-right: 0.35rem;
    animation: oro-pulse 1.6s infinite;
}

@keyframes oro-pulse {
    0%, 100% { opacity: 1; box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.4); }
    50% { opacity: 0.55; box-shadow: 0 0 0 6px rgba(52, 211, 153, 0); }
}

@media (max-width: 720px) {
    .oro-o2-value { font-size: 1.7rem; }
    .oro-clock { font-size: 1.5rem; }
    .block-container { padding-top: 1.4rem; }
}
</style>
"""


def page_setup() -> None:
    st.set_page_config(
        page_title=f"{APP_NAME} · Simulación de respirometría",
        page_icon="◉",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def apply_theme() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def page_header(eyebrow: str, title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="oro-header">
            <div class="oro-eyebrow">{html.escape(eyebrow)}</div>
            <h1>{html.escape(title)}</h1>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sidebar_brand() -> None:
    st.markdown(
        """
        <div class="oro-brand">
            <div class="oro-brand-mark">◉</div>
            <div>
                <div class="oro-brand-title">OROBOROS</div>
                <div class="oro-brand-sub">DATALAB</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sidebar_status(engine) -> None:
    status_class = engine.status
    chamber_temps = " · ".join(
        f"{chamber.config.temperature_c:.0f} °C" for chamber in engine.chambers
    )
    st.markdown(
        f"""
        <div class="oro-side-status">
            <div class="oro-side-clock">{engine.clock_text}</div>
            <div class="oro-side-row">
                <span>Estado</span>
                <strong><span class="oro-status {status_class}">{engine.status_label}</span></strong>
            </div>
            <div class="oro-side-row">
                <span>Velocidad</span>
                <strong>{engine.speed:g}×</strong>
            </div>
            <div class="oro-side-row">
                <span>Eventos</span>
                <strong>{len(engine.events)}</strong>
            </div>
            <div class="oro-side-row">
                <span>Temperaturas</span>
                <strong>{chamber_temps}</strong>
            </div>
            <div class="oro-side-note">
                {html.escape(APP_TAGLINE)}.<br>
                Los coeficientes del modelo son ilustrativos y configurables.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def kpi_card(label: str, value: str, sub: str = "", accent: str = "cyan") -> str:
    return f"""
    <div class="oro-kpi {html.escape(accent)}">
        <div class="oro-kpi-label">{html.escape(label)}</div>
        <div class="oro-kpi-value">{value}</div>
        <div class="oro-kpi-sub">{html.escape(sub)}</div>
    </div>
    """


def kpi_row(cards: list[tuple[str, str, str, str]]) -> None:
    """Renderiza una fila de KPI: (label, value, sub, accent)."""
    inner = "".join(kpi_card(*card) for card in cards)
    st.markdown(f'<div class="oro-kpi-grid">{inner}</div>', unsafe_allow_html=True)


def status_badge(status: str) -> str:
    label = {"running": "SIMULANDO", "paused": "EN PAUSA", "idle": "EN ESPERA"}.get(
        status, status.upper()
    )
    return f'<span class="oro-status {status}">{label}</span>'


def chamber_card(engine, index: int) -> str:
    chamber = engine.chambers[index]
    config = chamber.config
    css_class = "c1" if index == 0 else "c2"
    o2_pct = max(0.0, min(chamber.o2 / max(chamber.initial_o2, 1e-9) * 100.0, 100.0))
    bar_class = "low" if o2_pct < 25 else ""
    rate = 0.0
    try:
        from simulation.models import respiration_rate

        rate = respiration_rate(chamber, chamber.state_dict())
    except Exception:
        pass

    active = chamber.active_components()
    chips = []
    for key, level in list(active.items())[:4]:
        if level <= 1e-6:
            continue
        try:
            spec = get_component(key)
            chips.append(
                f'<span class="oro-chip"><i style="background:{spec.color}"></i>{html.escape(spec.name)}</span>'
            )
        except KeyError:
            continue
    remaining = max(0, len([v for v in active.values() if v > 1e-6]) - len(chips))
    if remaining:
        chips.append(f'<span class="oro-chip">+{remaining} más</span>')
    if not chips:
        chips.append('<span class="oro-empty">Sin componentes incorporados</span>')

    status = engine.status_label if engine.status != "idle" else "EN ESPERA"
    status_class = engine.status

    return f"""
    <div class="oro-chamber {css_class}">
        <div class="oro-chamber-top">
            <div class="oro-chamber-id"><span class="oro-dot"></span>{html.escape(config.name.upper())}</div>
            <div class="oro-status {status_class}">{status}</div>
        </div>
        <div class="oro-o2">
            <span class="oro-o2-value">{chamber.o2:.1f}</span>
            <span class="oro-o2-unit">µmol/L O₂</span>
        </div>
        <div class="oro-bar"><span class="{bar_class}" style="width:{o2_pct:.1f}%"></span></div>
        <div class="oro-chamber-grid">
            <div><span>Temperatura</span><strong>{config.temperature_c:.1f} °C</strong></div>
            <div><span>Flujo respiratorio</span><strong>{rate:.3f}</strong></div>
            <div><span>O₂ consumido</span><strong>{engine.o2_consumed(index):.1f} µmol/L</strong></div>
            <div><span>Muestra</span><strong>{config.sample_mass_mg + chamber.biomass_mg:.2f} mg</strong></div>
        </div>
        <div class="oro-chips">{''.join(chips)}</div>
    </div>
    """


def note(text: str, variant: str = "") -> None:
    st.markdown(
        f'<div class="oro-note {variant}">{text}</div>',
        unsafe_allow_html=True,
    )


def disclaimer_note() -> None:
    note(
        f"<strong>Nota metodológica.</strong> {html.escape(DISCLAIMER)}",
        "amber",
    )


def section_title(text: str) -> None:
    st.markdown(f'<div class="oro-section-title">{html.escape(text)}</div>', unsafe_allow_html=True)


def initialize_session_state() -> None:
    from simulation.engine import SimulationEngine

    if "engine" not in st.session_state:
        st.session_state.engine = SimulationEngine()
    if "nav" not in st.session_state:
        st.session_state.nav = "Dashboard"
    if "toast" in st.session_state:
        st.toast(st.session_state.pop("toast"))
