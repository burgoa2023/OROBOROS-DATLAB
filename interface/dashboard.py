"""Vista general del laboratorio."""

from __future__ import annotations

import streamlit as st

from interface import charts
from interface.theme import chamber_card, disclaimer_note, kpi_row, page_header, section_title


def render_dashboard(engine) -> None:
    page_header(
        "Panel de control",
        "Dashboard del laboratorio",
        "Estado global del experimento, indicadores de ambas cámaras y evolución de las variables científicas en tiempo real.",
    )

    @st.fragment(run_every=2.0)
    def dashboard_fragment() -> None:
        engine.tick()
        event_count = len(engine.events)

        o2_diff = engine.chambers[0].o2 - engine.chambers[1].o2
        kpi_row(
            [
                ("Estado del ensayo", engine.status_label, f"Velocidad {engine.speed:g}×", "blue"),
                ("Tiempo simulado", engine.clock_text, f"{engine.sim_time:.1f} min acumulados", "cyan"),
                ("Eventos registrados", str(event_count), "Incorporaciones de componentes", "grey"),
                (
                    "Δ O₂ entre cámaras",
                    f"{o2_diff:+.1f}",
                    "µmol/L (Cámara 1 − Cámara 2)",
                    "amber" if abs(o2_diff) > 5 else "cyan",
                ),
            ]
        )

        col1, col2 = st.columns(2, gap="medium")
        with col1:
            st.markdown(chamber_card(engine, 0), unsafe_allow_html=True)
        with col2:
            st.markdown(chamber_card(engine, 1), unsafe_allow_html=True)

        st.write("")
        chart_left, chart_right = st.columns(2, gap="medium")
        with chart_left:
            st.plotly_chart(
                charts.oxygen_figure(engine, height=310),
                width="stretch",
                config=charts.PLOTLY_RENDER_CONFIG,
            )
        with chart_right:
            st.plotly_chart(
                charts.respiration_figure(engine, height=310),
                width="stretch",
                config=charts.PLOTLY_RENDER_CONFIG,
            )

        section_title("Actividad experimental reciente")
        events_df = engine.events_df()
        if events_df.empty:
            st.markdown(
                '<div class="oro-empty">Todavía no se han incorporado componentes. '
                "Usa la sección «Sustratos y componentes» para comenzar.</div>",
                unsafe_allow_html=True,
            )
        else:
            recent = events_df.sort_values("time", ascending=False).head(6)
            rows = []
            for _, event in recent.iterrows():
                minutes = int(event["time"])
                seconds = int(round((event["time"] - minutes) * 60))
                rows.append(
                    f'<div class="oro-event-row">'
                    f'<span class="oro-event-time">{minutes:02d}:{seconds:02d}</span>'
                    f'<span class="oro-event-chamber">C{int(event["chamber"])}</span>'
                    f'<span style="color:#dbe4f0">{event["name"]}</span>'
                    f'<span style="margin-left:auto;color:#6b7f9e;font-size:0.68rem">'
                    f'{event["category"]} · dosis {event["dose"]:g}</span>'
                    f"</div>"
                )
            st.markdown("".join(rows), unsafe_allow_html=True)

        st.write("")
        st.plotly_chart(
            charts.comparison_figure(engine, height=380),
            width="stretch",
            config=charts.PLOTLY_RENDER_CONFIG,
        )

        if engine.status == "idle" and engine.sim_time == 0:
            st.info(
                "El laboratorio está listo. Abre «Simulación en vivo» para iniciar "
                "el reloj experimental, o incorpora componentes desde el panel de sustratos."
            )
        if any(ch.o2 < 15 for ch in engine.chambers):
            st.warning(
                "Una cámara se encuentra por debajo de 15 µmol/L de O₂. "
                "La limitación por oxígeno está reduciendo el flujo respiratorio."
            )

    dashboard_fragment()

    st.write("")
    disclaimer_note()
