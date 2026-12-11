"""Simulación en vivo con reloj y controles experimentales."""

from __future__ import annotations

import streamlit as st

from interface import charts
from interface.theme import chamber_card, kpi_row, page_header, section_title
from simulation.components import get_component, list_components
from utils.export import build_payload
from utils.storage import save_experiment


def render_live_simulation(engine) -> None:
    page_header(
        "Experimento en curso",
        "Simulación en vivo",
        "Controla el reloj experimental, observa la evolución de las dos cámaras e incorpora componentes durante el ensayo.",
    )

    # ------------------------------------------------------------------
    # Controles (fuera del fragmento para no interrumpir su uso)
    # ------------------------------------------------------------------
    c1, c2, c3, c4, c5 = st.columns([1, 1, 1, 1, 1.15])
    if c1.button("▶  Iniciar", type="primary", width="stretch", disabled=engine.status == "running"):
        engine.start()
    if c2.button("⏸  Pausar", width="stretch", disabled=engine.status != "running"):
        engine.pause()
    if c3.button("⏵  Continuar", width="stretch", disabled=engine.status != "paused"):
        engine.resume()
    if c4.button("⟲  Reiniciar", width="stretch"):
        engine.reset()
        st.toast("Experimento reiniciado.")
    if c5.button("⏭  Avanzar un intervalo", width="stretch"):
        engine.advance(engine.advance_interval)
        st.toast(f"Avance manual de {engine.advance_interval:g} min.")

    control_left, control_mid, control_right = st.columns([1.1, 1, 2])
    with control_left:
        speed = st.selectbox(
            "Velocidad de simulación",
            options=[0.5, 1.0, 2.0, 5.0, 10.0],
            index=[0.5, 1.0, 2.0, 5.0, 10.0].index(engine.speed)
            if engine.speed in [0.5, 1.0, 2.0, 5.0, 10.0]
            else 1,
            format_func=lambda value: f"{value:g}×",
            key="live_speed_select",
        )
        engine.set_speed(speed)
    with control_mid:
        interval = st.number_input(
            "Intervalo manual (min)",
            min_value=1.0,
            max_value=60.0,
            value=float(engine.advance_interval),
            step=1.0,
            key="live_advance_interval",
        )
        engine.advance_interval = float(interval)
    with control_right:
        st.markdown(
            '<div class="oro-note" style="margin-top:1.65rem">'
            "Selecciona velocidad y usa los controles para gobernar el reloj. "
            "La simulación se actualiza sin recargar la página."
            "</div>",
            unsafe_allow_html=True,
        )

    # ------------------------------------------------------------------
    # Panel de visualización en vivo
    # ------------------------------------------------------------------
    @st.fragment(run_every=0.8)
    def live_fragment() -> None:
        engine.tick()

        status_class = "running" if engine.status == "running" else engine.status
        live_dot = '<span class="oro-live-dot"></span>' if engine.status == "running" else ""
        st.markdown(
            f"""
            <div class="oro-stage-wrap">
                <div>
                    <div class="oro-clock-sub">Reloj experimental</div>
                    <div class="oro-clock">{engine.clock_text}</div>
                </div>
                <div style="text-align:right">
                    <div class="oro-clock-sub">Estado</div>
                    <div class="oro-status {status_class}" style="font-size:0.72rem;padding:0.4rem 0.7rem">
                        {live_dot}{engine.status_label}
                    </div>
                </div>
                <div>
                    <div class="oro-clock-sub">Velocidad</div>
                    <div style="font-size:1.1rem;font-weight:700;color:#dbe4f0">{engine.speed:g}×</div>
                </div>
                <div>
                    <div class="oro-clock-sub">Eventos</div>
                    <div style="font-size:1.1rem;font-weight:700;color:#dbe4f0">{len(engine.events)}</div>
                </div>
                <div>
                    <div class="oro-clock-sub">Tiempo real por minuto simulado</div>
                    <div style="font-size:0.82rem;color:#8ea0bd">
                        {60.0 / max(engine.speed, 0.1):.1f} s
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        kpi_row(
            [
                (
                    engine.chambers[0].config.name + " · O₂",
                    f"{engine.chambers[0].o2:.1f}",
                    f"Consumo {engine.o2_consumed(0):.1f} µmol/L ({engine.o2_consumed_pct(0):.1f} %)",
                    "cyan",
                ),
                (
                    engine.chambers[1].config.name + " · O₂",
                    f"{engine.chambers[1].o2:.1f}",
                    f"Consumo {engine.o2_consumed(1):.1f} µmol/L ({engine.o2_consumed_pct(1):.1f} %)",
                    "blue",
                ),
                (
                    "Duración simulada",
                    f"{engine.sim_time:.1f} min",
                    f"{len(engine.events)} incorporaciones registradas",
                    "grey",
                ),
            ]
        )

        chart_left, chart_right = st.columns(2, gap="medium")
        with chart_left:
            st.plotly_chart(
                charts.oxygen_figure(engine, height=330),
                width="stretch",
                config=charts.PLOTLY_RENDER_CONFIG,
            )
        with chart_right:
            st.plotly_chart(
                charts.respiration_figure(engine, height=330),
                width="stretch",
                config=charts.PLOTLY_RENDER_CONFIG,
            )

        cols = st.columns(2, gap="medium")
        with cols[0]:
            st.markdown(chamber_card(engine, 0), unsafe_allow_html=True)
        with cols[1]:
            st.markdown(chamber_card(engine, 1), unsafe_allow_html=True)

        st.write("")
        st.plotly_chart(
            charts.comparison_figure(engine, height=380),
            width="stretch",
            config=charts.PLOTLY_RENDER_CONFIG,
        )

        section_title("Línea temporal de eventos")
        st.plotly_chart(
            charts.event_timeline_figure(engine, height=185),
            width="stretch",
            config=charts.PLOTLY_RENDER_CONFIG,
        )

    live_fragment()

    st.write("")
    with st.expander("Incorporar componente durante el ensayo", expanded=False):
        add_left, add_mid, add_right, add_action = st.columns([2.2, 0.9, 1, 1])
        options = [(spec.category, spec.key) for spec in list_components()]
        selected = add_left.selectbox(
            "Componente",
            options=[key for _, key in options],
            format_func=lambda key: f"{get_component(key).category} · {get_component(key).name}",
            key="live_add_component",
        )
        dose = add_mid.number_input(
            "Dosis",
            min_value=0.1,
            max_value=20.0,
            value=float(get_component(selected).default_dose),
            step=0.1,
            key="live_add_dose",
        )
        target = add_right.radio(
            "Cámara",
            options=[0, 1],
            format_func=lambda index: engine.chambers[index].config.name,
            horizontal=True,
            key="live_add_target",
        )
        if add_action.button("Incorporar", type="primary", width="stretch"):
            event = engine.add_component(target, selected, dose)
            st.toast(f"{event.name} incorporado a {event.chamber_name} en t = {event.time:.2f} min.")

    with st.expander("Guardar experimento en el historial", expanded=False):
        name = st.text_input(
            "Nombre del experimento",
            value=engine.experiment_name or "",
            placeholder="Ej.: Ensayo de sustratos con ADP",
            key="live_experiment_name",
        )
        if st.button("Guardar en historial", type="primary"):
            engine.experiment_name = name.strip()
            payload = build_payload(engine, name)
            path = save_experiment(payload)
            st.success(f"Experimento guardado como «{payload['name']}» ({path.name}).")

    if engine.events:
        events_df = engine.events_df().copy()
        events_df["t (min)"] = events_df["time"].map(lambda value: f"{value:.2f}")
        st.dataframe(
            events_df[["t (min)", "chamber_name", "name", "category", "dose"]].rename(
                columns={
                    "chamber_name": "Cámara",
                    "name": "Componente",
                    "category": "Categoría",
                    "dose": "Dosis",
                }
            ),
            width="stretch",
            hide_index=True,
            height=220,
        )
