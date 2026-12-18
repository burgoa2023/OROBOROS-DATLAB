# Simulador Oroboros DatLab

Aplicación web de escritorio para practicar respiración mitocondrial y calibración de O₂. La interfaz sigue DatLab 7.4 y las instrucciones docentes están en español.

## Abrir el simulador

Ejecuta estos comandos con Node.js 24 en la carpeta del proyecto.

```powershell
npm.cmd ci
npm.cmd run dev
```

Abre la dirección que muestra Vite en Chrome o Edge. `npm.cmd test` verifica el modelo, la selección de intervalos y la calibración. `npm.cmd run build` genera la versión estática en `dist/`.

## Practicar

- **Registros de ejemplo.** Abren con el registro completo a la vista. Pulsa **Iniciar** para reproducirlo desde el principio.
- **Respiración.** Inicia el reloj, aplica malato y luego ADP en A, B o ambas. Los cambios de las curvas dependen del tiempo y de la cámara elegidos. Con los registros de laboratorio disponibles en local, el modelo usa los tramos observados en el registro de referencia. El tramo de malato corresponde a la adición conjunta de piruvato y malato.
- **Marks y Graph.** Selecciona Y1 o Y2 y usa `Shift` + arrastre izquierdo para marcar un tramo. `Shift` + arrastre derecho recorta o borra. `F2` abre la tabla de estadísticas. `F4` registra un evento en el instante actual y `Ctrl` + clic lo registra en un instante visible.
- **Calibration.** Inicia el caso docente sintético de aire y cero. Para cada cámara, marca dos tramos estables sobre la curva azul. Abre **Calibration** y asigna las marcas a R1 y R0 para aplicar el ajuste lineal. El gráfico muestra la concentración calculada después de aplicar la calibración.

## Compartir la demo

La [demo de esta contribución](https://ales1404.github.io/oroboros_VersionAS/) está alojada en el repositorio personal de la autora. La aplicación del equipo está preparada en `web/` y se puede ejecutar con los comandos anteriores desde esa carpeta.

Esta versión incluye un modelo docente en TypeScript y un registro sintético. Las grabaciones de laboratorio y los materiales originales se manejan en la copia local.

## Preparar registros de laboratorio en local

Abre copias de los archivos `.DLD` en DatLab 7.4. En **File → Export → Data to text file**, selecciona **Full range**, **All plots**, segundos, CSV separado por comas y exportación de eventos.

`scripts/prepare_cases.py` convierte los CSV a `src/cases.json`. Pasa primero el registro de referencia que contiene los eventos `1M` y `2D` en cada cámara. El simulador usa ese orden para estimar las tres etapas de la práctica local.

```powershell
python scripts/prepare_cases.py "referencia.csv" "registro02.csv" "registro03.csv"
```

El navegador dibuja las muestras y los eventos del archivo preparado. Las marcas, anotaciones y calibraciones se mantienen durante la sesión de práctica.
