"""Comparación experimental entre las dos cámaras."""

from __future__ import annotations

import numpy as np
import streamlit as st

from analytics.comparison import comparison_summary, comparison_table
from analytics.statistics import filter_time, summary_table
from interface import charts
from interface.theme import kpi_row, note, page_header, section_title
from simulation.components import get_component


def _active_chips(engine, index: int) -> str:
    chamber = engine.chambers[index]
    chips = []
    for key, level in chamber.active_components().items():
        if level <= 1e-6:
            continue
        try:
            spec = get_component(key)
        except KeyError:
            continue
        chips.append(
            f'<span class="oro-chip"><i style="background:{spec.color}"></i>'
            f"{spec.name} · {level:.2f}</span>"
        )
    return "".join(chips) if chips else '<span class="oro-empty">Sin componentes activos</span>'


def _fmt(value: float, digits: int = 3, suffix: str = "", signed: bool = False) -> str:
    if not np.isfinite(value):
        return "—"
    pattern = f"{{:+.{digits}f}}" if signed else f"{{:.{digits}f}}"
    return pattern.format(value) + suffix


def render_comparison(engine) -> None:
    page_header(
        "Lectura cruzada",
        "Comparación experimental",
        "Curvas superpuestas, divergencia entre cámaras y resumen estadístico del mismo ensayo.",
    )

    series = engine.series_df()
    if series.empty or engine.sim_time <= 0:
        st.info(
            "Todavía no hay datos suficientes. Inicia la simulación en «Simulación en vivo» "
            "e incorpora componentes distintos en cada cámara."
        )
        return

    max_time = float(series["time"].max())
    interval = st.slider(
        "Intervalo de análisis (min)",
        min_value=0.0,
        max_value=max(max_time, 0.1),
        value=(0.0, max(max_time, 0.1)),
        step=0.5,
        key="comparison_interval",
    )
    filtered = filter_time(series, interval[0], interval[1])
    summary = comparison_summary(filtered)

    kpi_row(
        [
            (
                "Diferencia final de O₂",
                _fmt(summary["o2_final_diff"], 2, "", signed=True),
                "µmol/L (C1 − C2)",
                "amber" if abs(summary["o2_final_diff"]) > 5 else "cyan",
            ),
            (
                "Diferencia relativa",
                _fmt(summary["o2_pct_diff"], 1, " %", signed=True),
                "respecto a la Cámara 1",
                "grey",
            ),
            (
                "Máxima divergencia",
                _fmt(summary["o2_max_divergence"], 2),
                "µmol/L",
                "grey",
            ),
            (
                "Correlación de O₂",
                _fmt(summary["o2_correlation"], 3),
                "Pearson entre cámaras",
                "blue",
            ),
            (
                "Área entre curvas",
                _fmt(summary["o2_area_between"], 1),
                "µmol·min/L",
                "grey",
            ),
        ]
    )

    st.plotly_chart(
        charts.comparison_figure_from_df(filtered, height=430),
        width="stretch",
        config=charts.PLOTLY_RENDER_CONFIG,
    )

    left, right = st.columns([1.15, 1], gap="medium")
    with left:
        section_title("Resumen cuantitativo")
        table = comparison_table(summary)
        table["Valor"] = table["Valor"].map(
            lambda value: _fmt(value, 3, signed=True) if isinstance(value, float) else value
        )
        st.dataframe(table, width="stretch", hide_index=True, height=430)
        note(
            "El área entre curvas se calcula integrando la diferencia absoluta de O₂ "
            "en el intervalo seleccionado. Los valores negativos indican mayor consumo "
            "en la Cámara 2."
        )
    with right:
        section_title("Componentes por cámara")
        for index in (0, 1):
            chamber = engine.chambers[index]
            st.markdown(
                f"""
                <div class="oro-chamber {'c1' if index == 0 else 'c2'}" style="margin-bottom:0.8rem">
                    <div class="oro-chamber-top">
                        <div class="oro-chamber-id"><span class="oro-dot"></span>{chamber.config.name.upper()}</div>
                        <div class="oro-status">{chamber.active_component_count()} activos</div>
                    </div>
                    <div class="oro-chips">{_active_chips(engine, index)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        section_title("Diferencias de flujo respiratorio")
        flow_rows = [
            {
                "Métrica": "Diferencia media de flujo",
                "Valor": _fmt(summary["flow_mean_diff"], 3, signed=True),
                "Unidad": "µmol·L⁻¹·min⁻¹",
            },
            {
                "Métrica": "Cociente de flujo medio (C1/C2)",
                "Valor": _fmt(summary["flow_ratio"], 3),
                "Unidad": "—",
            },
            {
                "Métrica": "Correlación de flujo",
                "Valor": _fmt(summary["flow_correlation"], 3),
                "Unidad": "Pearson",
            },
        ]
        st.dataframe(flow_rows, width="stretch", hide_index=True)

    st.write("")
    st.plotly_chart(
        charts.metric_figure(
            filtered,
            "respiration",
            title="Flujo respiratorio comparado",
            height=330,
            y_title="R (µmol·L⁻¹·min⁻¹)",
            events=engine.events,
            show_events=True,
        ),
        width="stretch",
        config=charts.PLOTLY_RENDER_CONFIG,
    )

    with st.expander("Estadísticos completos del intervalo", expanded=False):
        st.dataframe(
            summary_table(filtered).round(3),
            width="stretch",
            hide_index=True,
        )
