"""Análisis estadístico de las series registradas."""

from __future__ import annotations

import numpy as np
import streamlit as st

from analytics.statistics import (
    METRIC_LABELS,
    METRIC_SHORT,
    chamber_correlation,
    correlation_matrix,
    filter_time,
    linear_trend,
    summary_table,
)
from interface import charts
from interface.theme import note, page_header, section_title


def _fmt(value: float, digits: int = 4) -> str:
    if not np.isfinite(value):
        return "—"
    return f"{value:.{digits}f}"


def render_analytics(engine) -> None:
    page_header(
        "Estadística descriptiva e inferencial",
        "Análisis estadístico",
        "Estadísticos por cámara, tendencias lineales, correlaciones y selección de intervalos temporales.",
    )

    series = engine.series_df()
    if series.empty or engine.sim_time <= 0:
        st.info(
            "No hay datos suficientes. Ejecuta una simulación y registra componentes "
            "para habilitar el análisis estadístico."
        )
        return

    max_time = float(series["time"].max())
    control_left, control_mid = st.columns([1.3, 2])
    with control_left:
        metric = st.selectbox(
            "Variable de análisis",
            options=list(METRIC_LABELS.keys()),
            format_func=lambda key: METRIC_LABELS[key],
            key="analytics_metric",
        )
    with control_mid:
        interval = st.slider(
            "Intervalo temporal (min)",
            min_value=0.0,
            max_value=max(max_time, 0.1),
            value=(0.0, max(max_time, 0.1)),
            step=0.5,
            key="analytics_interval",
        )

    filtered = filter_time(series, interval[0], interval[1])
    if filtered.empty:
        st.warning("El intervalo seleccionado no contiene datos.")
        return

    chamber_names = list(filtered["chamber"].drop_duplicates())
    trend_columns = st.columns(len(chamber_names) or 1)
    for column, chamber in zip(trend_columns, chamber_names):
        chamber_df = filtered[filtered["chamber"] == chamber].sort_values("time")
        trend = linear_trend(chamber_df["time"], chamber_df[metric])
        values = chamber_df[metric]
        with column:
            st.metric(
                f"{chamber} · {METRIC_SHORT[metric]}",
                f"{values.iloc[-1]:.2f}",
                delta=f"{values.iloc[-1] - values.iloc[0]:+.2f} en el intervalo",
            )
            st.caption(
                f"Pendiente OLS {_fmt(trend['slope'])} /min · R² {_fmt(trend['r2'], 3)} · "
                f"p = {_fmt(trend['p_value'], 3)} · n = {len(chamber_df)}"
            )

    st.write("")
    scatter_columns = st.columns(len(chamber_names) or 1, gap="medium")
    for column, chamber in zip(scatter_columns, chamber_names):
        chamber_df = filtered[filtered["chamber"] == chamber].sort_values("time")
        trend = linear_trend(chamber_df["time"], chamber_df[metric])
        with column:
            st.plotly_chart(
                charts.trend_scatter_figure(
                    filtered,
                    metric,
                    chamber,
                    trend["slope"],
                    trend["intercept"],
                    height=300,
                ),
                width="stretch",
                config=charts.PLOTLY_RENDER_CONFIG,
            )

    st.write("")
    section_title("Tabla de estadísticos")
    table = summary_table(filtered)
    if not table.empty:
        st.dataframe(
            table.round(4),
            width="stretch",
            hide_index=True,
            height=320,
        )

    st.write("")
    section_title("Correlación entre cámaras")
    corr_value = chamber_correlation(filtered, metric, method="pearson")
    spearman = chamber_correlation(filtered, metric, method="spearman")
    corr_left, corr_right = st.columns([1, 1.2], gap="medium")
    with corr_left:
        st.metric("Pearson · " + METRIC_SHORT[metric], f"{corr_value:.4f}" if np.isfinite(corr_value) else "—")
        st.metric(
            "Spearman · " + METRIC_SHORT[metric],
            f"{spearman:.4f}" if np.isfinite(spearman) else "—",
        )
        note(
            "La correlación se calcula emparejando las observaciones de ambas cámaras "
            "en los mismos instantes de tiempo. Con series simuladas, valores próximos "
            "a 1 indican una evolución temporal similar, no una réplica experimental."
        )
    with corr_right:
        st.plotly_chart(
            charts.correlation_figure(filtered, metric, height=310),
            width="stretch",
            config=charts.PLOTLY_RENDER_CONFIG,
        )

    with st.expander("Matriz de correlación multivariable", expanded=False):
        matrix = correlation_matrix(filtered)
        if not matrix.empty:
            st.plotly_chart(
                charts.heatmap_figure(matrix, height=max(380, 34 * len(matrix.columns))),
                width="stretch",
                config=charts.PLOTLY_RENDER_CONFIG,
            )
            st.dataframe(matrix.round(3), width="stretch")
        else:
            st.info("No hay suficientes variables con datos para construir la matriz.")
