"""Panel interactivo de sustratos y componentes."""

from __future__ import annotations

import streamlit as st

from interface.theme import disclaimer_note, kpi_row, note, page_header, section_title
from simulation.components import (
    CATEGORIES,
    CATEGORY_COLORS,
    get_component,
    list_components,
)


def _params_text(spec) -> str:
    params = spec.params
    if "rmax" in params:
        return f"Rmax {params['rmax']:.2f} · Ks {params['ks']:.2f} · k_uso {params['k_use']:.3f}"
    if "adp_gain" in params:
        return f"Ganancia {params['adp_gain']:.2f} · K_ADP {params['kadp']:.2f}"
    if "strength" in params:
        return f"Fuerza {params['strength']:.2f} · decaimiento {params['k_decay']:.3f} min⁻¹"
    if "gain" in params:
        return f"Ganancia {params['gain']:.2f} · decaimiento {params['k_decay']:.3f} min⁻¹"
    if "mass_mg" in params:
        return f"Aporte {params['mass_mg']:.2f} mg por dosis"
    if "leak_add" in params:
        return f"k_leak +{params['leak_add']:.4f} min⁻¹ por dosis"
    return "Parámetros configurables"


def render_components_panel(engine) -> None:
    page_header(
        "Catálogo experimental",
        "Sustratos y componentes",
        "Incorpora componentes a cualquiera de las dos cámaras. Cada incorporación queda registrada en la línea temporal y modifica el modelo matemático.",
    )

    kpi_row(
        [
            ("Cámara 1 · activos", str(engine.chambers[0].active_component_count()), "componentes en el medio", "cyan"),
            ("Cámara 2 · activos", str(engine.chambers[1].active_component_count()), "componentes en el medio", "blue"),
            ("Eventos totales", str(len(engine.events)), "incorporaciones registradas", "grey"),
            ("Estado", engine.status_label, f"t = {engine.sim_time:.1f} min", "amber"),
        ]
    )

    tabs = st.tabs(CATEGORIES)
    for tab, category in zip(tabs, CATEGORIES):
        with tab:
            components = list_components(category)
            columns = st.columns(3, gap="medium")
            for index, spec in enumerate(components):
                with columns[index % 3]:
                    with st.container(border=True):
                        color = CATEGORY_COLORS.get(category, "#94a3b8")
                        st.markdown(
                            f'<div style="display:flex;align-items:center;gap:0.45rem;margin-bottom:0.2rem">'
                            f'<span style="width:8px;height:8px;border-radius:50%;background:{color};'
                            f'box-shadow:0 0 10px {color}"></span>'
                            f'<strong style="color:#f1f5f9">{spec.name}</strong>'
                            f"</div>",
                            unsafe_allow_html=True,
                        )
                        st.caption(spec.description)
                        st.markdown(
                            f'<div style="font-size:0.66rem;color:#6b7f9e;margin-bottom:0.45rem">'
                            f"{_params_text(spec)}</div>",
                            unsafe_allow_html=True,
                        )
                        dose = st.number_input(
                            "Dosis (u.a.)",
                            min_value=0.1,
                            max_value=20.0,
                            value=float(spec.default_dose),
                            step=0.1,
                            key=f"catalog_dose_{spec.key}",
                        )
                        button_left, button_right = st.columns(2)
                        if button_left.button(
                            "→ Cámara 1",
                            width="stretch",
                            key=f"catalog_add1_{spec.key}",
                        ):
                            event = engine.add_component(0, spec.key, dose)
                            st.toast(f"{event.name} → Cámara 1 · t = {event.time:.2f} min")
                        if button_right.button(
                            "→ Cámara 2",
                            width="stretch",
                            key=f"catalog_add2_{spec.key}",
                        ):
                            event = engine.add_component(1, spec.key, dose)
                            st.toast(f"{event.name} → Cámara 2 · t = {event.time:.2f} min")

    st.write("")
    section_title("Composición actual de las cámaras")
    left, right = st.columns(2, gap="medium")
    for column, index in ((left, 0), (right, 1)):
        chamber = engine.chambers[index]
        with column:
            active = chamber.active_components()
            chips = []
            for key, level in active.items():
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
            body = "".join(chips) if chips else '<span class="oro-empty">Cámara vacía</span>'
            st.markdown(
                f"""
                <div class="oro-chamber {'c1' if index == 0 else 'c2'}" style="min-height:100px">
                    <div class="oro-chamber-top">
                        <div class="oro-chamber-id"><span class="oro-dot"></span>{chamber.config.name.upper()}</div>
                        <div class="oro-status">{chamber.active_component_count()} componentes</div>
                    </div>
                    <div class="oro-chips">{body}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.write("")
    section_title("Historial experimental")
    events = engine.events_df()
    if events.empty:
        note(
            "Todavía no se ha incorporado ningún componente. Pulsa uno de los botones "
            "«→ Cámara 1» o «→ Cámara 2» para registrar un evento experimental."
        )
    else:
        display = events.copy()
        display["t (min)"] = display["time"].map(lambda value: f"{value:.2f}")
        st.dataframe(
            display[["t (min)", "chamber_name", "name", "category", "dose"]].rename(
                columns={
                    "chamber_name": "Cámara",
                    "name": "Componente",
                    "category": "Categoría",
                    "dose": "Dosis",
                }
            ),
            width="stretch",
            hide_index=True,
            height=260,
        )

        with st.expander("Reiniciar experimento", expanded=False):
            confirm = st.checkbox(
                "Confirmo que quiero borrar la serie temporal y el historial de eventos actual.",
                key="components_reset_confirm",
            )
            if st.button("Reiniciar experimento", disabled=not confirm, key="components_reset_btn"):
                engine.reset()
                st.toast("Experimento reiniciado.")
                st.rerun()

    st.write("")
    disclaimer_note()
