"""Configuración del simulador y documentación del modelo."""

from __future__ import annotations

import streamlit as st

from interface.theme import disclaimer_note, kpi_row, page_header, section_title
from simulation.components import (
    COMPONENTS,
    PARAM_LABELS,
    get_component,
    update_component_parameter,
)
from utils.configuration import APP_VERSION, EXPERIMENTS_DIR
from utils.storage import delete_experiment, list_saved_experiments


def render_settings(engine) -> None:
    page_header(
        "Preferencias y metodología",
        "Configuración",
        "Ajustes de simulación, documentación de ecuaciones y gestión de los datos almacenados.",
    )

    kpi_row(
        [
            ("Versión", APP_VERSION, "OROBOROS DATALAB", "cyan"),
            ("Cámaras", str(len(engine.chambers)), "independientes", "blue"),
            ("Experimentos guardados", str(len(list_saved_experiments())), "en data/experiments", "grey"),
            ("Estado del motor", engine.status_label, f"t = {engine.sim_time:.2f} min", "amber"),
        ]
    )

    left, right = st.columns([1, 1], gap="medium")
    with left:
        section_title("Simulación")
        speed = st.selectbox(
            "Velocidad de simulación",
            options=[0.5, 1.0, 2.0, 5.0, 10.0],
            index=[0.5, 1.0, 2.0, 5.0, 10.0].index(engine.speed)
            if engine.speed in [0.5, 1.0, 2.0, 5.0, 10.0]
            else 1,
            format_func=lambda value: f"{value:g}×",
            key="settings_speed",
        )
        engine.set_speed(speed)
        interval = st.number_input(
            "Intervalo de avance manual (min)",
            min_value=1.0,
            max_value=60.0,
            value=float(engine.advance_interval),
            step=1.0,
            key="settings_advance_interval",
        )
        engine.advance_interval = float(interval)
        st.caption(
            "Con velocidad 1×, un segundo real equivale a un minuto simulado. "
            "El avance manual integra el intervalo sin cambiar el estado del reloj."
        )

        section_title("Cámaras")
        rows = []
        for index, chamber in enumerate(engine.chambers, start=1):
            cfg = chamber.config
            rows.append(
                {
                    "Cámara": cfg.name,
                    "T (°C)": cfg.temperature_c,
                    "O₂ inicial": cfg.initial_o2_umol_l,
                    "Volumen (mL)": cfg.volume_ml,
                    "Masa (mg)": cfg.sample_mass_mg,
                    "k_leak (min⁻¹)": cfg.k_leak,
                }
            )
        st.dataframe(rows, width="stretch", hide_index=True)
        st.caption("Edita los parámetros completos desde las secciones «Cámara 1» y «Cámara 2».")

        section_title("Datos")
        saved = list_saved_experiments()
        st.code(str(EXPERIMENTS_DIR), language=None)
        confirm_delete = st.checkbox(
            f"Confirmo borrar los {len(saved)} experimentos guardados",
            key="settings_delete_all_confirm",
            disabled=not saved,
        )
        if st.button(
            "Vaciar historial de experimentos",
            disabled=not saved or not confirm_delete,
            key="settings_delete_all",
        ):
            for entry in saved:
                delete_experiment(entry["filename"])
            st.toast("Historial de experimentos vaciado.")
            st.rerun()

    with right:
        section_title("Documentación del modelo")
        st.markdown(
            """
            **Variables de estado**

            - `O₂`: concentración de oxígeno disuelto (µmol/L).
            - `Sᵢ`: nivel de sustrato *i* (u.a.).
            - `A`: nivel de ADP (u.a.).
            - `Iⱼ`, `Uₖ`: niveles de inhibidores y desacopladores (u.a.).

            **Flujo respiratorio**

            ```
            R = (R_basal + Σ Rmaxᵢ·Sᵢ/(Ksᵢ+Sᵢ))
                · f_masa · f_volumen · f_T
                · (1 + g_ADP·A/(K_ADP+A))
                · 1/(1 + Σ fuerzaⱼ·Iⱼ)
                · (1 + Σ gananciaₖ·Uₖ)
                · O₂/(O₂ + 5)
            ```

            **Balance de oxígeno**

            ```
            dO₂/dt = -R + k_leak·(O₂_sat - O₂)
            dSᵢ/dt = -k_usoᵢ·Sᵢ
            dA/dt  = -k_decay·A
            dIⱼ/dt = -k_decayⱼ·Iⱼ
            dUₖ/dt = -k_decayₖ·Uₖ
            ```

            **Factores auxiliares**

            - `f_T = 2^((T−25)/10)` (Q10).
            - `f_masa = (masa_muestra + biomasa)/2`.
            - `f_volumen = 2/volumen_mL`.
            - `O₂_sat(T) = 250 − 2·(T−25)`, acotado inferiormente.

            **Unidades:** tiempo en minutos, flujo en µmol·L⁻¹·min⁻¹.

            **Limitaciones:** cámara bien mezclada, sin gradientes espaciales, sin
            estequiometría explícita de ATP ni potencial de membrana. Las constantes
            son ilustrativas.
            """
        )
        disclaimer_note()

        with st.expander("Ajuste avanzado de parámetros de componentes", expanded=False):
            st.caption(
                "Modifica los coeficientes del catálogo para la sesión actual. Los cambios "
                "se aplican de inmediato a la evaluación del modelo. Al reiniciar la "
                "aplicación se recuperan los valores por defecto."
            )
            component_key = st.selectbox(
                "Componente",
                options=list(COMPONENTS.keys()),
                format_func=lambda key: f"{get_component(key).category} · {get_component(key).name}",
                key="settings_component_key",
            )
            spec = get_component(component_key)
            with st.form(f"component_params_form_{component_key}"):
                columns = st.columns(2)
                values: dict[str, float] = {}
                for index, (parameter, default) in enumerate(spec.params.items()):
                    values[parameter] = columns[index % 2].number_input(
                        PARAM_LABELS.get(parameter, parameter),
                        min_value=0.0,
                        max_value=100.0,
                        value=float(default),
                        step=0.001,
                        format="%.4f",
                        key=f"component_param_{component_key}_{parameter}",
                    )
                if st.form_submit_button("Aplicar parámetros del componente", type="primary"):
                    for parameter, value in values.items():
                        update_component_parameter(component_key, parameter, value)
                    st.success(f"Parámetros de {spec.name} actualizados para la sesión.")
