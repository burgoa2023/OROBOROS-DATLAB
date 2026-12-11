"""OROBOROS DATALAB · aplicación principal.

Ejecutar con:
    streamlit run app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st  # noqa: E402

from interface.analytics_view import render_analytics  # noqa: E402
from interface.chamber_views import render_chamber_view  # noqa: E402
from interface.comparison_view import render_comparison  # noqa: E402
from interface.components_panel import render_components_panel  # noqa: E402
from interface.dashboard import render_dashboard  # noqa: E402
from interface.history_view import render_history  # noqa: E402
from interface.live_simulation import render_live_simulation  # noqa: E402
from interface.settings_view import render_settings  # noqa: E402
from interface.theme import (  # noqa: E402
    apply_theme,
    initialize_session_state,
    page_setup,
    sidebar_brand,
    sidebar_status,
)
from utils.configuration import APP_VERSION  # noqa: E402

NAV_OPTIONS = [
    "Dashboard",
    "Simulación en vivo",
    "Cámara 1",
    "Cámara 2",
    "Sustratos y componentes",
    "Comparación experimental",
    "Análisis estadístico",
    "Historial de simulaciones",
    "Configuración",
]


@st.fragment(run_every=2.0)
def sidebar_live_status() -> None:
    """Mantiene el reloj y el estado visibles en la barra lateral."""
    engine = st.session_state.get("engine")
    if engine is None:
        return
    engine.tick()
    sidebar_status(engine)


def main() -> None:
    page_setup()
    apply_theme()
    initialize_session_state()
    engine = st.session_state.engine

    pending_nav = st.session_state.pop("_pending_nav", None)
    if pending_nav in NAV_OPTIONS:
        st.session_state.nav = pending_nav

    with st.sidebar:
        sidebar_brand()
        st.markdown('<div class="oro-side-label">Navegación</div>', unsafe_allow_html=True)
        nav = st.radio(
            "Navegación",
            options=NAV_OPTIONS,
            key="nav",
            label_visibility="collapsed",
        )
        sidebar_live_status()
        st.markdown(
            f"""
            <div style="font-size:0.62rem;color:#4b5d7a;margin-top:1rem;letter-spacing:0.08em;text-align:center">
                OROBOROS DATALAB · v{APP_VERSION}<br>Simulación científica de respirometría
            </div>
            """,
            unsafe_allow_html=True,
        )

    if nav == "Dashboard":
        render_dashboard(engine)
    elif nav == "Simulación en vivo":
        render_live_simulation(engine)
    elif nav == "Cámara 1":
        render_chamber_view(engine, 0)
    elif nav == "Cámara 2":
        render_chamber_view(engine, 1)
    elif nav == "Sustratos y componentes":
        render_components_panel(engine)
    elif nav == "Comparación experimental":
        render_comparison(engine)
    elif nav == "Análisis estadístico":
        render_analytics(engine)
    elif nav == "Historial de simulaciones":
        render_history(engine)
    elif nav == "Configuración":
        render_settings(engine)


if __name__ == "__main__":
    main()
