"""Vistas detalladas de cada cámara."""

from __future__ import annotations

import streamlit as st

from analytics.statistics import summary_table
from interface import charts
from interface.theme import chamber_card, kpi_row, note, page_header, section_title
from simulation.components import get_component, list_components


def render_chamber_view(engine, index: int) -> None:
    chamber = engine.chambers[index]
    config = chamber.config
    number = index + 1

    page_header(
        f"Cámara {number}",
        f"Detalle de {config.name}",
        "Parámetros independientes, estado actual, componentes activos y análisis particular de esta cámara.",
    )

    kpi_row(
        [
            ("O₂ disuelto", f"{chamber.o2:.2f}", "µmol/L", "cyan" if index == 0 else "blue"),
            (
                "Consumo acumulado",
                f"{engine.o2_consumed(index):.2f}",
                f"µmol/L ({engine.o2_consumed_pct(index):.1f} % del inicial)",
                "grey",
            ),
            ("Temperatura", f"{config.temperature_c:.1f}", "°C", "grey"),
            ("Muestra total", f"{config.sample_mass_mg + chamber.biomass_mg:.2f}", "mg", "grey"),
            ("Componentes activos", str(chamber.active_component_count()), "incorporados al medio", "amber"),
        ]
    )

    st.markdown(chamber_card(engine, index), unsafe_allow_html=True)
    st.write("")

    with st.expander("Parámetros de la cámara", expanded=False):
        st.caption(
            "Los cambios de temperatura, volumen, masa y coeficientes se aplican de inmediato. "
            "La concentración inicial de O₂ solo se aplica al reiniciar el experimento."
        )
        with st.form(f"config_form_{index}"):
            col1, col2, col3 = st.columns(3)
            name = col1.text_input("Nombre", value=config.name, key=f"cfg_name_{index}")
            temperature = col2.number_input(
                "Temperatura (°C)",
                min_value=4.0,
                max_value=50.0,
                value=float(config.temperature_c),
                step=0.5,
                key=f"cfg_temp_{index}",
            )
            initial_o2 = col3.number_input(
                "O₂ inicial (µmol/L)",
                min_value=20.0,
                max_value=400.0,
                value=float(config.initial_o2_umol_l),
                step=5.0,
                key=f"cfg_o2_{index}",
            )
            col4, col5, col6 = st.columns(3)
            volume = col4.number_input(
                "Volumen (mL)",
                min_value=0.2,
                max_value=20.0,
                value=float(config.volume_ml),
                step=0.1,
                key=f"cfg_vol_{index}",
            )
            mass = col5.number_input(
                "Masa de muestra (mg)",
                min_value=0.0,
                max_value=50.0,
                value=float(config.sample_mass_mg),
                step=0.1,
                key=f"cfg_mass_{index}",
            )
            basal = col6.number_input(
                "Respiración basal (µmol·L⁻¹·min⁻¹)",
                min_value=0.0,
                max_value=5.0,
                value=float(config.basal_rate),
                step=0.01,
                format="%.3f",
                key=f"cfg_basal_{index}",
            )
            col7, col8 = st.columns(2)
            leak = col7.number_input(
                "Coeficiente de intercambio gaseoso k_leak (min⁻¹)",
                min_value=0.0,
                max_value=0.2,
                value=float(config.k_leak),
                step=0.0005,
                format="%.4f",
                key=f"cfg_leak_{index}",
            )
            submitted = col8.form_submit_button("Aplicar parámetros", type="primary", width="stretch")
        if submitted:
            engine.update_chamber_config(
                index,
                name=name.strip() or config.name,
                temperature_c=temperature,
                initial_o2_umol_l=initial_o2,
                volume_ml=volume,
                sample_mass_mg=mass,
                basal_rate=basal,
                k_leak=leak,
            )
            st.success("Parámetros aplicados a la cámara.")
            st.rerun()

    st.write("")
    chart_left, chart_right = st.columns(2, gap="medium")
    with chart_left:
        st.plotly_chart(
            charts.chamber_metric_figure(engine, config.name, "o2", height=310),
            width="stretch",
            config=charts.PLOTLY_RENDER_CONFIG,
        )
    with chart_right:
        st.plotly_chart(
            charts.chamber_metric_figure(engine, config.name, "respiration", height=310),
            width="stretch",
            config=charts.PLOTLY_RENDER_CONFIG,
        )

    st.write("")
    section_title("Incorporar componente a esta cámara")
    add_left, add_mid, add_right = st.columns([2.4, 1, 1])
    options = [spec.key for spec in list_components()]
    selected = add_left.selectbox(
        "Componente",
        options=options,
        format_func=lambda key: f"{get_component(key).category} · {get_component(key).name}",
        key=f"chamber_add_select_{index}",
    )
    dose = add_mid.number_input(
        "Dosis",
        min_value=0.1,
        max_value=20.0,
        value=float(get_component(selected).default_dose),
        step=0.1,
        key=f"chamber_add_dose_{index}",
    )
    if add_right.button("Incorporar", type="primary", width="stretch", key=f"chamber_add_btn_{index}"):
        event = engine.add_component(index, selected, dose)
        st.toast(f"{event.name} incorporado en t = {event.time:.2f} min.")
        st.rerun()

    st.write("")
    left, right = st.columns([1.1, 1], gap="medium")
    with left:
        section_title("Componentes activos")
        active = chamber.active_components()
        rows = []
        for key, level in active.items():
            if level <= 1e-6:
                continue
            try:
                spec = get_component(key)
            except KeyError:
                continue
            rows.append(
                {
                    "Componente": spec.name,
                    "Categoría": spec.category,
                    "Nivel (u.a.)": round(level, 3),
                    "Efecto": spec.effect,
                }
            )
        if rows:
            st.dataframe(rows, width="stretch", hide_index=True)
        else:
            st.markdown(
                '<div class="oro-empty">No hay componentes activos en esta cámara.</div>',
                unsafe_allow_html=True,
            )

        st.write("")
        section_title("Eventos de esta cámara")
        events = engine.chamber_events(index)
        if events:
            st.dataframe(
                [
                    {
                        "t (min)": round(event.time, 2),
                        "Componente": event.name,
                        "Categoría": event.category,
                        "Dosis": event.dose,
                    }
                    for event in events
                ],
                width="stretch",
                hide_index=True,
            )
        else:
            st.markdown(
                '<div class="oro-empty">Sin eventos registrados.</div>',
                unsafe_allow_html=True,
            )

    with right:
        section_title("Estadísticos de la cámara")
        series = engine.series_df()
        chamber_series = series[series["chamber"] == config.name]
        table = summary_table(chamber_series)
        if not table.empty:
            st.dataframe(
                table[
                    ["Variable", "Media", "Desv. est.", "Mín.", "Máx.", "Δ total", "Tendencia/min"]
                ].round(3),
                width="stretch",
                hide_index=True,
            )
        else:
            st.markdown(
                '<div class="oro-empty">Sin datos suficientes.</div>',
                unsafe_allow_html=True,
            )
        note(
            "Los estadísticos se calculan sobre la serie registrada por el motor "
            "de simulación, no sobre réplicas experimentales independientes."
        )
