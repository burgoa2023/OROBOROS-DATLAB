# OROBOROS DATALAB

**Plataforma web de simulación científica y análisis de respirometría.**

El repositorio también incluye una [interfaz docente basada en DatLab 7.4](web/README.md)
en `web/`, desarrollada con React y TypeScript. Permite practicar Graph, Marks,
eventos y calibración en el navegador. [Ver demo](https://ales1404.github.io/oroboros_VersionAS/).
Se ejecuta de forma autónoma con su modelo docente; la integración con el motor
de Python del equipo se puede evaluar a partir de esta versión.

OROBOROS DATALAB es un laboratorio virtual interactivo con dos cámaras
experimentales independientes. Permite iniciar un ensayo, incorporar sustratos,
ADP, inhibidores y desacopladores en cada cámara, y observar en tiempo real cómo
evolucionan la concentración de oxígeno, el flujo respiratorio y el resto de
variables del modelo.

> **Aviso científico:** los coeficientes bioquímicos incluidos son **valores
> ilustrativos y configurables**. No proceden de un ajuste experimental validado
> y no deben interpretarse como constantes científicas reales.

---

## 1. Funcionalidades

- **Dashboard** con estado global, indicadores de ambas cámaras y gráficos en vivo.
- **Simulación en vivo** con reloj experimental, velocidad ajustable y controles
  de iniciar, pausar, continuar, reiniciar y avanzar un intervalo.
- **Dos cámaras independientes** con temperatura, O₂ inicial, volumen, masa de
  muestra, respiración basal y coeficiente de intercambio gaseoso propios.
- **Panel de componentes** organizado en sustratos respiratorios, ADP,
  inhibidores, desacopladores y otros componentes.
- **Eventos experimentales** marcados en la línea temporal y registrados con su
  instante de incorporación.
- **Comparación experimental** con curvas superpuestas, divergencia, área entre
  curvas, diferencias porcentuales y correlaciones.
- **Análisis estadístico** con media, mediana, desviación estándar, varianza,
  mínimo, máximo, tendencia OLS, R², p-valor y matrices de correlación.
- **Historial persistente** en `data/experiments/` con exportación a CSV, Excel
  y JSON.
- **Interfaz oscura** con paleta azul eléctrico/cian, tarjetas de laboratorio y
  gráficos Plotly interactivos.

---

## 2. Instalación

Requiere Python 3.11 o superior (probado con Python 3.14 en Windows).

```bash
python -m pip install -r requirements.txt
```

Dependencias principales:

| Paquete | Uso |
| --- | --- |
| Streamlit | Aplicación web e interactividad |
| NumPy | Cálculo numérico |
| SciPy | Integración de ecuaciones diferenciales (`solve_ivp`) |
| Pandas | Series temporales y tablas |
| Plotly | Visualización científica interactiva |
| Statsmodels | Tendencias OLS y p-valores |
| openpyxl | Exportación a Excel |

---

## 3. Ejecución

```bash
streamlit run app.py
```

Streamlit abrirá la aplicación en `http://localhost:8501`.

### Publicarla en internet

Consulta **[DEPLOY.md](DEPLOY.md)** para desplegarla gratis en Streamlit
Community Cloud, Hugging Face Spaces, Render o mediante un enlace temporal.
El proyecto ya incluye `requirements.txt`, `runtime.txt`, `Procfile`,
`render.yaml` y `Dockerfile`.

### Flujo de uso recomendado

1. Abre **Sustratos y componentes** e incorpora, por ejemplo, glutamato a la
   Cámara 1 y succinato a la Cámara 2.
2. Añade ADP a una cámara para observar el incremento transitorio del flujo
   respiratorio.
3. Entra en **Simulación en vivo**, pulsa **Iniciar** y ajusta la velocidad.
4. Incorpora inhibidores o desacopladores durante el ensayo y observa los
   marcadores en la línea temporal.
5. Revisa **Comparación experimental** y **Análisis estadístico**.
6. Guarda el experimento y expórtalo desde **Historial de simulaciones**.

Con velocidad `1×`, un segundo real equivale a un minuto simulado.

---

## 4. Estructura del proyecto

```
OROBOROS DEMO PAG/
├── app.py                    # Punto de entrada y navegación
├── requirements.txt
├── README.md
├── .streamlit/
│   └── config.toml           # Tema oscuro de Streamlit
├── simulation/
│   ├── engine.py             # Reloj, controles, eventos, series
│   ├── chamber.py            # Estado de cada cámara, integración ODE
│   ├── models.py             # Ecuaciones, unidades y supuestos
│   └── components.py         # Catálogo y parámetros ilustrativos
├── analytics/
│   ├── statistics.py         # Descriptivos, OLS, correlaciones
│   └── comparison.py         # Diferencias entre cámaras
├── interface/
│   ├── theme.py              # Tema visual y tarjetas
│   ├── charts.py             # Gráficos Plotly
│   ├── dashboard.py
│   ├── live_simulation.py
│   ├── chamber_views.py
│   ├── components_panel.py
│   ├── comparison_view.py
│   ├── analytics_view.py
│   ├── history_view.py
│   └── settings_view.py
├── utils/
│   ├── configuration.py      # Constantes y rutas
│   ├── export.py             # CSV, Excel, JSON
│   └── storage.py            # Historial en disco
├── tests/
│   └── test_simulation.py    # Pruebas del motor
└── data/
    └── experiments/          # Experimentos guardados (.json)
```

La interfaz está separada del motor: `simulation/` no importa nada de
`interface/`, y `analytics/` trabaja únicamente con DataFrames.

---

## 5. Modelo matemático

### 5.1 Variables de estado por cámara

| Símbolo | Significado | Unidad |
| --- | --- | --- |
| `O2` | Oxígeno disuelto | µmol·L⁻¹ |
| `S_i` | Nivel del sustrato *i* | u.a. |
| `A` | Nivel de ADP | u.a. |
| `I_j` | Nivel del inhibidor *j* | u.a. |
| `U_k` | Nivel del desacoplador *k* | u.a. |

### 5.2 Flujo respiratorio

```
R = (R_basal + Σ Rmax_i · S_i / (Ks_i + S_i))
    · f_masa · f_volumen · f_T
    · (1 + g_ADP · A / (K_ADP + A))
    · 1 / (1 + Σ fuerza_j · I_j)
    · (1 + Σ ganancia_k · U_k)
    · O2 / (O2 + K_O2)
```

con `K_O2 = 5 µmol/L`, `f_T = 2^((T−25)/10)`,
`f_masa = (masa_muestra + biomasa)/2` y `f_volumen = 2/volumen_mL`.

### 5.3 Ecuaciones diferenciales

```
dO2/dt = -R + k_leak · (O2_sat - O2)

dS_i/dt = -k_uso_i · S_i
dA/dt   = -k_decay_ADP · A
dI_j/dt = -k_decay_j · I_j
dU_k/dt = -k_decay_k · U_k
```

La saturación de oxígeno se aproxima como
`O2_sat(T) = 250 − 2·(T−25)` µmol/L, acotada inferiormente.

El sistema se integra con `scipy.integrate.solve_ivp` (LSODA) en subpasos de
como máximo 0,5 min simulados, con un integrador Euler de respaldo.

### 5.4 Supuestos y limitaciones

- Cámara perfectamente mezclada, sin gradientes espaciales.
- La temperatura solo modula la velocidad mediante Q10.
- No se modelan ATP, potencial de membrana ni estequiometría completa.
- Los niveles de componentes son magnitudes relativas (u.a.).
- Las constantes son ilustrativas y editables desde **Configuración**.

---

## 6. Interpretación de los componentes

| Categoría | Efecto en el modelo |
| --- | --- |
| Sustratos respiratorios | Incrementan `R` mediante saturación Michaelis-Menten y se consumen con cinética de primer orden. |
| ADP | Pulso que incrementa transitoriamente `R` y decae exponencialmente. |
| Inhibidores | Atenúan `R` mediante un factor `1/(1+Σ fuerza·nivel)`. |
| Desacopladores | Incrementan `R` y decaen en el tiempo. |
| Muestra biológica | Escala `f_masa` y, por tanto, el flujo total. |
| Reoxigenación | Incrementa `k_leak` y la transferencia de O₂ hacia la cámara. |

Los coeficientes de cada componente se muestran en el panel y pueden ajustarse
en **Configuración → Ajuste avanzado de parámetros de componentes**.

---

## 7. Estadística y comparación

- Descriptivos por cámara y variable en el intervalo seleccionado.
- Tendencia lineal por mínimos cuadrados ordinarios (statsmodels), con
  pendiente por minuto, R² y p-valor.
- Correlación de Pearson y Spearman entre cámaras para la variable elegida.
- Matriz de correlación multivariable.
- Comparación de O₂: diferencia media y final, divergencia máxima, área entre
  curvas, diferencia porcentual y cociente de flujos medios.

Las correlaciones se calculan emparejando observaciones en los mismos instantes
de tiempo. Con datos simulados miden similitud dinámica, no replicabilidad
experimental.

---

## 8. Historial y exportación

Cada guardado crea un JSON en `data/experiments/` con:

- nombre, fecha y hora;
- duración y velocidad;
- parámetros de ambas cámaras;
- eventos de incorporación;
- serie temporal completa;
- estadísticos calculados;
- modelo y aviso metodológico.

Desde **Historial de simulaciones** se puede descargar:

- `CSV` de la serie temporal;
- `CSV` de eventos;
- `Excel` con hojas Resumen, Serie_Temporal, Eventos y Estadisticos;
- `JSON` completo.

También se pueden reutilizar los parámetros de un experimento guardado o
eliminarlo del historial.

---

## 9. Notas de desarrollo

- El motor no depende de Streamlit y puede probarse de forma aislada:
  ```python
  from simulation.engine import SimulationEngine

  engine = SimulationEngine()
  engine.add_component(0, "glutamate", 1.0)
  engine.advance(30)
  print(engine.chambers[0].o2)
  ```
- La simulación en vivo usa fragmentos de Streamlit con `run_every`, de modo
  que los gráficos se actualizan sin recargar la página.
- Para sustituir los valores ilustrativos por datos experimentales validados,
  edita `simulation/components.py` o usa el editor de parámetros de la interfaz.

### Pruebas

```bash
python -m unittest discover -s tests -v
```

Las pruebas verifican independencia de cámaras, respuesta a ADP e inhibidores,
registro temporal de eventos, reinicio, no negatividad del oxígeno y exportación.

---

## 10. Limitación metodológica

Este software es una herramienta de simulación y docencia. No debe utilizarse
para tomar decisiones clínicas, regulatorias o de laboratorio sin una validación
experimental independiente de los modelos y constantes empleados.
