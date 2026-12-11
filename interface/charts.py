"""Gráficos científicos interactivos con Plotly."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from analytics.statistics import METRIC_LABELS, METRIC_SHORT, pivot_metric
from utils.configuration import CHAMBER_COLORS

FALLBACK_COLORS = ["#22d3ee", "#3b82f6", "#a78bfa", "#f59e0b", "#34d399"]

FONT = dict(family="Segoe UI, Inter, Arial, sans-serif", color="#cbd5e1", size=12)


def _color_for(chamber: str, index: int = 0) -> str:
    return CHAMBER_COLORS.get(chamber, FALLBACK_COLORS[index % len(FALLBACK_COLORS)])


def _base_layout(
    fig: go.Figure,
    title: str,
    height: int,
    x_title: str = "Tiempo simulado (min)",
    y_title: str = "",
    show_legend: bool = True,
) -> None:
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=13, color="#dbe4f0", family="Segoe UI, Arial, sans-serif"),
            x=0.01,
            xanchor="left",
            y=0.97,
        ),
        height=height,
        margin=dict(l=56, r=18, t=54, b=46),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=FONT,
        hovermode="x unified",
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11, color="#9fb2cc"),
        ),
    )
    fig.update_xaxes(
        title_text=x_title,
        title_font=dict(size=11, color="#7b8fae"),
        gridcolor="#14203a",
        zeroline=False,
        linecolor="#1c2a44",
        tickfont=dict(size=10, color="#8ea0bd"),
    )
    fig.update_yaxes(
        title_text=y_title,
        title_font=dict(size=11, color="#7b8fae"),
        gridcolor="#14203a",
        zeroline=False,
        linecolor="#1c2a44",
        tickfont=dict(size=10, color="#8ea0bd"),
    )


def _add_events(fig: go.Figure, events, chambers: list[str] | None = None, y_max: float | None = None) -> None:
    if events is None or len(events) == 0:
        return
    if isinstance(events, pd.DataFrame):
        event_dicts = events.to_dict(orient="records")
    else:
        event_dicts = [event.__dict__ for event in events]
    for event in event_dicts:
        if chambers and event.get("chamber_name") not in chambers:
            continue
        fig.add_vline(
            x=float(event.get("time", 0.0)),
            line_width=1,
            line_dash="dot",
            line_color=event.get("color", "#64748b"),
            opacity=0.45,
        )


def metric_figure(
    df: pd.DataFrame,
    metric: str,
    title: str | None = None,
    height: int = 340,
    y_title: str | None = None,
    events=None,
    show_events: bool = False,
) -> go.Figure:
    """Gráfico de líneas de una variable para las cámaras presentes en ``df``."""
    fig = go.Figure()
    if not df.empty and metric in df:
        for index, chamber in enumerate(df["chamber"].drop_duplicates()):
            chamber_df = df[df["chamber"] == chamber].sort_values("time")
            fig.add_trace(
                go.Scatter(
                    x=chamber_df["time"],
                    y=chamber_df[metric],
                    name=chamber,
                    mode="lines",
                    line=dict(color=_color_for(chamber, index), width=2.4),
                    hovertemplate=(
                        f"<b>{chamber}</b><br>t = %{{x:.2f}} min<br>"
                        f"valor = %{{y:.3f}}<extra></extra>"
                    ),
                )
            )
    if show_events:
        _add_events(fig, events)

    _base_layout(
        fig,
        title or METRIC_SHORT.get(metric, metric),
        height,
        y_title=y_title or METRIC_LABELS.get(metric, metric),
    )
    if df.empty or metric not in df:
        fig.add_annotation(
            text="Sin datos todavía. Inicia la simulación para registrar la evolución.",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
            font=dict(size=12, color="#5f7394"),
        )
    return fig


def oxygen_figure(engine, height: int = 360, show_events: bool = True) -> go.Figure:
    return metric_figure(
        engine.series_df(),
        "o2",
        title="Concentración de oxígeno disuelto",
        height=height,
        y_title="O₂ (µmol/L)",
        events=engine.events,
        show_events=show_events,
    )


def respiration_figure(engine, height: int = 340, show_events: bool = False) -> go.Figure:
    return metric_figure(
        engine.series_df(),
        "respiration",
        title="Flujo de consumo de oxígeno",
        height=height,
        y_title="R (µmol·L⁻¹·min⁻¹)",
        events=engine.events,
        show_events=show_events,
    )


def chamber_metric_figure(engine, chamber_name: str, metric: str, height: int = 300) -> go.Figure:
    df = engine.series_df()
    df = df[df["chamber"] == chamber_name]
    events = [e for e in engine.events if e.chamber_name == chamber_name]
    return metric_figure(
        df,
        metric,
        title=f"{METRIC_SHORT.get(metric, metric)} · {chamber_name}",
        height=height,
        events=events,
        show_events=True,
    )


def comparison_figure(engine, height: int = 430) -> go.Figure:
    """Curvas superpuestas de O₂ y diferencia entre cámaras."""
    return comparison_figure_from_df(engine.series_df(), height)


def comparison_figure_from_df(df: pd.DataFrame, height: int = 430) -> go.Figure:
    """Igual que :func:`comparison_figure` pero a partir de un DataFrame."""
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.13,
        row_heights=[0.62, 0.38],
        subplot_titles=("Concentración de oxígeno", "Diferencia de O₂ (Cámara 1 − Cámara 2)"),
    )
    o2 = pivot_metric(df, "o2")
    if not o2.empty:
        for index, chamber in enumerate(o2.columns):
            fig.add_trace(
                go.Scatter(
                    x=o2.index,
                    y=o2[chamber],
                    name=chamber,
                    mode="lines",
                    line=dict(color=_color_for(chamber, index), width=2.4),
                    hovertemplate=f"{chamber}: %{{y:.2f}} µmol/L<extra></extra>",
                ),
                row=1,
                col=1,
            )
        if o2.shape[1] >= 2 and o2.shape[0] > 1:
            delta = o2.iloc[:, 0] - o2.iloc[:, 1]
            fig.add_trace(
                go.Scatter(
                    x=delta.index,
                    y=delta,
                    name="Δ O₂",
                    mode="lines",
                    line=dict(color="#a78bfa", width=2),
                    fill="tozeroy",
                    fillcolor="rgba(167, 139, 250, 0.12)",
                    hovertemplate="Δ = %{y:.2f} µmol/L<extra></extra>",
                ),
                row=2,
                col=1,
            )
            fig.add_hline(y=0, line_color="#334155", line_width=1, row=2, col=1)

    _base_layout(fig, "Comparación experimental de cámaras", height, show_legend=True)
    fig.update_xaxes(title_text="Tiempo simulado (min)", row=2, col=1)
    fig.update_yaxes(title_text="O₂ (µmol/L)", row=1, col=1)
    fig.update_yaxes(title_text="Δ O₂ (µmol/L)", row=2, col=1)
    fig.update_annotations(font=dict(size=11, color="#8ea0bd"))
    if o2.empty:
        fig.add_annotation(
            text="Sin datos para comparar todavía.",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
            font=dict(size=12, color="#5f7394"),
        )
    return fig


def event_timeline_figure(engine, height: int = 200) -> go.Figure:
    fig = go.Figure()
    if engine.events:
        for chamber_index in range(len(engine.chambers)):
            chamber_events = [e for e in engine.events if e.chamber == chamber_index + 1]
            if not chamber_events:
                continue
            fig.add_trace(
                go.Scatter(
                    x=[e.time for e in chamber_events],
                    y=[e.chamber for e in chamber_events],
                    mode="markers+text",
                    text=[e.name for e in chamber_events],
                    textposition="top center",
                    textfont=dict(size=9, color="#b6c4d8"),
                    name=engine.chambers[chamber_index].config.name,
                    marker=dict(
                        size=11,
                        symbol="diamond",
                        color=[e.color for e in chamber_events],
                        line=dict(width=1, color="#0b1220"),
                    ),
                    hovertemplate=(
                        "<b>%{text}</b><br>t = %{x:.2f} min"
                        "<br>Cámara %{y}<extra></extra>"
                    ),
                )
            )
    _base_layout(
        fig,
        "Línea temporal de incorporaciones",
        height,
        y_title="",
        show_legend=False,
    )
    fig.update_yaxes(
        tickvals=[1, 2],
        ticktext=[c.config.name for c in engine.chambers],
        range=[0.4, 2.6],
        gridcolor="rgba(0,0,0,0)",
    )
    fig.update_xaxes(range=[0, max(engine.sim_time, 5.0)])
    if not engine.events:
        fig.add_annotation(
            text="Aún no se ha incorporado ningún componente.",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
            font=dict(size=11, color="#5f7394"),
        )
    return fig


def trend_scatter_figure(
    df: pd.DataFrame,
    metric: str,
    chamber: str,
    slope: float,
    intercept: float,
    height: int = 320,
) -> go.Figure:
    """Dispersión temporal con recta de tendencia OLS."""
    fig = go.Figure()
    chamber_df = df[df["chamber"] == chamber].sort_values("time")
    color = _color_for(chamber)
    fig.add_trace(
        go.Scatter(
            x=chamber_df["time"],
            y=chamber_df[metric],
            mode="markers",
            name="Observaciones",
            marker=dict(size=6, color=color, opacity=0.75),
            hovertemplate="t = %{x:.2f} min<br>valor = %{y:.3f}<extra></extra>",
        )
    )
    if np.isfinite(slope) and np.isfinite(intercept) and len(chamber_df) > 1:
        x_line = np.array([chamber_df["time"].min(), chamber_df["time"].max()])
        fig.add_trace(
            go.Scatter(
                x=x_line,
                y=intercept + slope * x_line,
                mode="lines",
                name="Tendencia OLS",
                line=dict(color="#f8fafc", width=1.8, dash="dash"),
            )
        )
    _base_layout(
        fig,
        f"Tendencia · {METRIC_SHORT.get(metric, metric)} · {chamber}",
        height,
        y_title=METRIC_LABELS.get(metric, metric),
    )
    return fig


def correlation_figure(df: pd.DataFrame, metric: str, height: int = 330) -> go.Figure:
    """Dispersión Cámara 1 frente a Cámara 2 con línea de identidad."""
    pivot = pivot_metric(df, metric)
    fig = go.Figure()
    if pivot.shape[1] >= 2:
        x = pivot.iloc[:, 0]
        y = pivot.iloc[:, 1]
        fig.add_trace(
            go.Scatter(
                x=x,
                y=y,
                mode="markers",
                name="Pares temporales",
                marker=dict(size=6, color="#22d3ee", opacity=0.65),
                hovertemplate="C1 = %{x:.2f}<br>C2 = %{y:.2f}<extra></extra>",
            )
        )
        lo = float(min(x.min(), y.min()))
        hi = float(max(x.max(), y.max()))
        fig.add_trace(
            go.Scatter(
                x=[lo, hi],
                y=[lo, hi],
                mode="lines",
                name="Identidad",
                line=dict(color="#64748b", width=1, dash="dot"),
            )
        )
    _base_layout(
        fig,
        f"Correlación entre cámaras · {METRIC_SHORT.get(metric, metric)}",
        height,
        x_title=f"{pivot.columns[0] if pivot.shape[1] else 'Cámara 1'}",
        y_title=f"{pivot.columns[1] if pivot.shape[1] > 1 else 'Cámara 2'}",
    )
    if pivot.shape[1] < 2:
        fig.add_annotation(
            text="Se necesitan datos de ambas cámaras.",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
            font=dict(size=12, color="#5f7394"),
        )
    return fig


def heatmap_figure(corr: pd.DataFrame, height: int = 430) -> go.Figure:
    fig = go.Figure(
        data=go.Heatmap(
            z=corr.values,
            x=corr.columns,
            y=corr.index,
            zmin=-1,
            zmax=1,
            colorscale=[
                [0.0, "#1d4ed8"],
                [0.5, "#0b1220"],
                [1.0, "#22d3ee"],
            ],
            colorbar=dict(
                title=dict(text="r", font=dict(color="#8ea0bd")),
                tickfont=dict(color="#8ea0bd"),
                outlinewidth=0,
            ),
            hovertemplate="%{y}<br>%{x}<br>r = %{z:.3f}<extra></extra>",
        )
    )
    _base_layout(fig, "Matriz de correlación", height, x_title="", y_title="", show_legend=False)
    fig.update_xaxes(tickfont=dict(size=9, color="#8ea0bd"), tickangle=-35)
    fig.update_yaxes(tickfont=dict(size=9, color="#8ea0bd"), autorange="reversed")
    return fig


PLOTLY_RENDER_CONFIG = dict(
    displaylogo=False,
    modeBarButtonsToRemove=["lasso2d", "select2d", "autoScale2d", "toggleSpikelines"],
    scrollZoom=False,
)


# Reexportado para quienes importan desde interface.charts
PLOTLY_CONFIG = PLOTLY_RENDER_CONFIG
