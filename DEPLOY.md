# Cómo publicar OROBOROS DATALAB en internet

Streamlit **no se despliega como una página estática** (Netlify, GitHub Pages,
Vercel estático): necesita un servidor Python que ejecute `app.py`. Estas son las
opciones recomendadas, de más sencilla a más flexible.

---

## Opción 1 · Streamlit Community Cloud (recomendada, gratis)

Es la plataforma oficial de Streamlit. Genera una URL pública permanente.

### Requisitos

- Cuenta de GitHub.
- Repositorio con el proyecto.
- Cuenta gratuita en <https://share.streamlit.io>.

### Pasos

1. Crea un repositorio nuevo en GitHub (puede ser público o privado).
2. Desde esta carpeta, sube el proyecto:

```bash
git init
git add .
git commit -m "OROBOROS DATALAB"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/OROBOROS-DATALAB.git
git push -u origin main
```

3. Entra en <https://share.streamlit.io> y pulsa **Create app**.
4. Elige **Deploy a public app from GitHub** e indica:
   - Repository: `TU_USUARIO/OROBOROS-DATALAB`
   - Branch: `main`
   - Main file path: `app.py`
5. Pulsa **Deploy**. En 1–3 minutos tendrás una URL similar a:

```
https://oroboros-datalab.streamlit.app
```

### Notas

- La app puede dormir tras un periodo sin visitas; se despierta al abrir el enlace.
- Los experimentos guardados en `data/experiments/` viven en un sistema de
  archivos efímero: se conservan mientras la instancia está activa, pero se
  pierden al reiniciar o redesplegar. Para conservarlos, descarga el CSV/Excel/JSON.
- No necesitas configurar secretos: la aplicación no usa credenciales.

---

## Opción 2 · Hugging Face Spaces (gratis, sin GitHub)

Útil si prefieres subir los archivos desde el navegador.

1. Crea cuenta en <https://huggingface.co>.
2. Entra en **New Space** → nombre `oroboros-datalab` → SDK **Streamlit** →
   hardware **CPU basic (free)**.
3. Sube el contenido del proyecto: `app.py`, `requirements.txt`, las carpetas
   `simulation/`, `analytics/`, `interface/`, `utils/`, `data/` y
   `.streamlit/config.toml`.
4. El archivo `README.md` del Space debe empezar con esta cabecera:

```yaml
---
title: OROBOROS DATALAB
emoji: 🧬
colorFrom: blue
colorTo: cyan
sdk: streamlit
sdk_version: 1.68.0
app_file: app.py
pinned: false
---
```

Puedes usar el archivo `README_HF.md` incluido en el proyecto como `README.md`
del Space.

5. El Space se construye automáticamente. Tu URL será:

```
https://huggingface.co/spaces/TU_USUARIO/oroboros-datalab
```

Nota: los Spaces gratuitos duermen tras 48 h sin actividad y despiertan solos.

---

## Opción 3 · Render (gratis con límites)

1. Crea cuenta en <https://render.com> y conecta tu repositorio de GitHub.
2. Pulsa **New → Blueprint** y selecciona el repositorio. Render leerá
   `render.yaml` e instalará las dependencias automáticamente.
3. Al terminar obtendrás una URL `https://oroboros-datalab.onrender.com`.

El plan gratuito suspende el servicio tras ~15 minutos sin tráfico; la primera
visita puede tardar alrededor de un minuto en arrancar.

---

## Opción 4 · Enlace temporal desde este ordenador

Si solo necesitas enseñar la aplicación ahora mismo, sin crear cuentas:

```powershell
# Terminal 1
streamlit run app.py

# Terminal 2 (descarga Cloudflare Tunnel y crea una URL pública)
Invoke-WebRequest -Uri https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe -OutFile cloudflared.exe
.\cloudflared.exe tunnel --url http://localhost:8501
```

Cloudflare mostrará una URL `https://algo.trycloudflare.com`. Funciona mientras
el ordenador y los dos procesos sigan encendidos. **No es permanente.**

---

## Despliegue con Docker (opcional)

El proyecto incluye un `Dockerfile` listo para Railway, Google Cloud Run,
Azure Container Apps, Fly.io o cualquier servidor con Docker:

```bash
docker build -t oroboros-datalab .
docker run -p 8501:8501 oroboros-datalab
```

Abre `http://localhost:8501`.

En Railway basta con conectar el repositorio; detectará el `Dockerfile` o usará
el `Procfile`.

---

## Checklist antes de publicar

- [x] `app.py` en la raíz del repositorio.
- [x] `requirements.txt` completo.
- [x] `.streamlit/config.toml` con el tema oscuro.
- [x] `runtime.txt` con Python 3.12.
- [x] Sin secretos ni rutas absolutas locales.
- [x] Pruebas: `python -m unittest discover -s tests -v`.

---

## ¿Cuál elegir?

| Plataforma | Coste | GitHub | URL | Persistencia de historial |
| --- | --- | --- | --- | --- |
| Streamlit Cloud | Gratis | Sí | Permanente | Efímera |
| Hugging Face Spaces | Gratis | No | Permanente | Efímera |
| Render | Gratis con suspensión | Sí | Permanente | Efímera |
| Cloudflare Tunnel | Gratis | No | Temporal | En tu PC |

Para una demo o entrega académica, **Streamlit Community Cloud** es la opción
más directa si tienes GitHub. Si no lo tienes, **Hugging Face Spaces** permite
subir los archivos desde el navegador.
