"""Historial de experimentos y exportación de resultados."""

from __future__ import annotations

import streamlit as st

from interface import charts
from interface.theme import kpi_row, note, page_header, section_title
from simulation.chamber import ChamberConfig
from utils.export import (
    events_df_from_payload,
    events_to_csv_bytes,
    payload_to_excel_bytes,
    payload_to_json_bytes,
    series_df_from_payload,
    series_to_csv_bytes,
)
from utils.storage import delete_experiment, list_saved_experiments


def render_history(engine) -> None:
    page_header(
        "Trazabilidad",
        "Historial de simulaciones",
        "Consulta experimentos guardados, revisa sus eventos y exporta los resultados en CSV, Excel o JSON.",
    )

    entries = list_saved_experiments()
    if not entries:
        st.info(
            "El historial está vacío. Guarda un experimento desde «Simulación en vivo» "
            "para conservar parámetros, eventos y series temporales."
        )
        note(
            "Los experimentos se almacenan como archivos JSON dentro de "
            "<code>data/experiments/</code> del proyecto."
        )
        return

    def label(entry: dict) -> str:
        created = str(entry.get("created_at", "")).replace("T", " ")[:16]
        return f"{entry['name']} · {created} · {entry['duration_min']:.1f} min"

    selected_label = st.selectbox(
        "Experimento guardado",
        options=[label(entry) for entry in entries],
        key="history_selection",
    )
    entry = next(item for item in entries if label(item) == selected_label)
    payload = entry["payload"]
    series = series_df_from_payload(payload)
    events = events_df_from_payload(payload)

    created = str(payload.get("created_at", "")).replace("T", " ")[:19]
    chambers = payload.get("chambers", [])
    kpi_row(
        [
            ("Experimento", str(payload.get("name", "—")), created, "cyan"),
            ("Duración", f"{payload.get('duration_min', 0.0):.1f} min", "tiempo simulado", "grey"),
            ("Eventos", str(len(payload.get("events", []))), "incorporaciones", "amber"),
            ("Cámaras", str(len(chambers)), "configuraciones guardadas", "blue"),
            ("Muestras de serie", str(len(series)), "registros temporales", "grey"),
        ]
    )

    st.write("")
    left, right = st.columns([1.5, 1], gap="medium")
    with left:
        section_title("Serie temporal guardada")
        st.plotly_chart(
            charts.metric_figure(
                series,
                "o2",
                title="Concentración de oxígeno · experimento guardado",
                height=320,
                y_title="O₂ (µmol/L)",
                events=events,
                show_events=True,
            ),
            width="stretch",
            config=charts.PLOTLY_RENDER_CONFIG,
        )
    with right:
        section_title("Parámetros iniciales")
        rows = []
        for index, chamber in enumerate(chambers, start=1):
            rows.append(
                {
                    "Cámara": f"C{index} · {chamber.get('name', '')}",
                    "T (°C)": chamber.get("temperature_c"),
                    "O₂ inicial": chamber.get("initial_o2_umol_l"),
                    "Volumen (mL)": chamber.get("volume_ml"),
                    "Masa (mg)": chamber.get("sample_mass_mg"),
                    "Basal": chamber.get("basal_rate"),
                }
            )
        st.dataframe(rows, width="stretch", hide_index=True)
        st.caption(
            f"Modelo: {payload.get('model', '—')}. {payload.get('disclaimer', '')}"
        )

    st.write("")
    st.plotly_chart(
        charts.metric_figure(
            series,
            "respiration",
            title="Flujo respiratorio · experimento guardado",
            height=300,
            y_title="R (µmol·L⁻¹·min⁻¹)",
            events=events,
            show_events=True,
        ),
        width="stretch",
        config=charts.PLOTLY_RENDER_CONFIG,
    )

    with st.expander("Eventos registrados", expanded=False):
        if events.empty:
            st.markdown('<div class="oro-empty">Este experimento no contiene eventos.</div>', unsafe_allow_html=True)
        else:
            st.dataframe(
                events[["time", "chamber_name", "name", "category", "dose"]].rename(
                    columns={
                        "time": "t (min)",
                        "chamber_name": "Cámara",
                        "name": "Componente",
                        "category": "Categoría",
                        "dose": "Dosis",
                    }
                ),
                width="stretch",
                hide_index=True,
            )

    with st.expander("Estadísticos guardados", expanded=False):
        stored_stats = payload.get("statistics", [])
        if stored_stats:
            st.dataframe(stored_stats, width="stretch", hide_index=True)
        else:
            st.info("Este experimento no incluye estadísticos.")

    st.write("")
    section_title("Exportación")
    export_cols = st.columns(4)
    base_name = str(payload.get("name", "experimento")).replace(" ", "_")
    with export_cols[0]:
        st.download_button(
            "CSV · serie temporal",
            data=series_to_csv_bytes(series),
            file_name=f"{base_name}_serie.csv",
            mime="text/csv",
            width="stretch",
            key=f"download_series_{entry['filename']}",
        )
    with export_cols[1]:
        st.download_button(
            "CSV · eventos",
            data=events_to_csv_bytes(events),
            file_name=f"{base_name}_eventos.csv",
            mime="text/csv",
            width="stretch",
            key=f"download_events_{entry['filename']}",
        )
    with export_cols[2]:
        st.download_button(
            "Excel completo",
            data=payload_to_excel_bytes(payload),
            file_name=f"{base_name}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
            key=f"download_excel_{entry['filename']}",
        )
    with export_cols[3]:
        st.download_button(
            "JSON completo",
            data=payload_to_json_bytes(payload),
            file_name=f"{base_name}.json",
            mime="application/json",
            width="stretch",
            key=f"download_json_{entry['filename']}",
        )

    st.write("")
    action_left, action_right = st.columns(2, gap="medium")
    with action_left:
        section_title("Reutilizar configuración")
        st.caption(
            "Carga los parámetros iniciales de este experimento en el simulador y "
            "comienza un ensayo nuevo. No se restaura el estado transitorio de los componentes."
        )
        if st.button("Cargar parámetros en el simulador", type="primary", key="history_reuse"):
            configs = [ChamberConfig.from_dict(chamber) for chamber in chambers]
            if len(configs) == 2:
                engine.restart_configs(configs)
                engine.experiment_name = ""
                st.session_state["_pending_nav"] = "Simulación en vivo"
                st.toast("Configuración cargada. Inicia un nuevo experimento.")
                st.rerun()
            else:
                st.error("El archivo no contiene dos cámaras válidas.")
    with action_right:
        section_title("Eliminar del historial")
        st.caption("Esta acción borra el archivo JSON guardado y no se puede deshacer.")
        confirm = st.checkbox(
            "Confirmo la eliminación de este experimento",
            key=f"history_delete_confirm_{entry['filename']}",
        )
        if st.button(
            "Eliminar experimento",
            disabled=not confirm,
            key=f"history_delete_{entry['filename']}",
        ):
            delete_experiment(entry["filename"])
            st.toast("Experimento eliminado del historial.")
            st.rerun()
