# ml/estatico — Reconocimiento de Señas Estáticas (LSCh)

Arquitectura de la app, catálogo Supabase y cómo registrar lecciones: ver el [README de la raíz](../../README.md).

Pipeline **offline** de **señas estáticas**: letras (manos) y expresiones (rostro). No es el backend de Handly. Los artefactos para la app se exportan a `frontend/public/tfjs_model*`.

Detección en tiempo real con un modelo **LSTM entrenado con MediaPipe**
sobre landmarks de manos y rostro.

---

## Tabla de Contenidos

1. [Requisitos Previos](#requisitos-previos)
2. [Instalación del Entorno](#instalación-del-entorno)
3. [Ejecución — Guía Paso a Paso](#ejecución--guía-paso-a-paso)
4. [Descripción de Archivos](#descripción-de-archivos)
5. [Estructura del Proyecto](#estructura-del-proyecto)

---

## Requisitos Previos

| Herramienta | Versión exacta | Cómo verificar | Dónde está fijada |
|---|---|---|---|
| Python | 3.11.9 | `python --version` | [.python-version](.python-version) |
| pip | Viene con Python | `pip --version` | [requirements.txt](requirements.txt) |
| Cámara web | Cualquiera (integrada o USB) | — | — |

> **Nota para Windows:** Si `python` no funciona en la terminal, prueba con `py` o verifica que Python esté en el PATH del sistema.

---

## Instalación del Entorno

### Paso 1 — Crear y activar el entorno virtual de Python

```bash
# Crear el entorno virtual (solo la primera vez)
python -m venv venv
```

```bash
# Activar en Windows (PowerShell o CMD)
venv\Scripts\activate

# Activar en macOS / Linux
source venv/bin/activate
```

Cuando esté activado, verás `(venv)` al inicio de tu línea de comandos. Para desactivarlo, escribe `deactivate`.

---

### Paso 2 — Instalar dependencias de Python

Con el entorno virtual activado:

```bash
pip install -r requirements.txt
```

Esto instala automáticamente:

| Librería | Versión | Para qué se usa |
|---|---|---|
| `opencv-python` | 4.9.0.80 | Captura de cámara y visualización |
| `mediapipe` | 0.10.14 | Detección de manos y rostro (landmarks) |
| `tensorflow` | 2.15.0 | Entrenamiento e inferencia del modelo LSTM |
| `scikit-learn` | 1.4.2 | Métricas de evaluación del modelo |
| `scipy` | 1.13.1 | Dependencia de `geometria_avanzada.py` |
| `numpy` | 1.26.4 | Operaciones matemáticas y arrays |
| `Pillow` | 10.3.0 | Procesamiento de imágenes |
| `matplotlib` | 3.8.4 | Gráficos y visualización de entrenamiento |

> La instalación puede tardar varios minutos la primera vez (especialmente TensorFlow).

---

## Ejecución — Guía Paso a Paso

> Señas estáticas: no requieren movimiento. Letras del alfabeto (A, B, C...) y
> expresiones faciales (alegre, triste, enojado, sorprendido, normal).

```bash
# 1. Capturar muestras con la cámara
python recolector_datos.py
# En el menú, elige [E] Señas Estáticas
# Luego [1] Nueva seña  o  [2] Agregar datos a una existente

# 2. Entrenar el modelo LSTM
python entrenar_modelo.py --modalidad manos    # Para letras (solo manos)
python entrenar_modelo.py --modalidad rostro   # Para expresiones (solo rostro)
python entrenar_modelo.py --modalidad ambos    # Para señas que usan manos + rostro

# 3. Probar el modelo en tiempo real con tu cámara
python testear_modelo.py
```

### Gestión de versiones del modelo (opcional)

```bash
# Ver y comparar versiones del modelo (nuevo vs. aprobado)
python guardar_semilla.py
```

---

## Descripción de Archivos

### Scripts Python

| Archivo | Descripción |
|---|---|
| [handly_utils.py](handly_utils.py) | Funciones y constantes compartidas: índices de landmarks, masking por modalidad, ponderación de features y normalización. El "núcleo" del proyecto. |
| [geometria_avanzada.py](geometria_avanzada.py) | Dependencia interna usada por los demás scripts (geometría/DTW). No se usa de forma activa en el flujo estático, pero es requerida para que las importaciones funcionen. |
| [recolector_datos.py](recolector_datos.py) | Herramienta de captura de datos con la cámara. Usa el menú [E] Señas Estáticas para grabar muestras (guardadas en `dataset/estatica/`). Nunca sobreescribe datos existentes. |
| [entrenar_modelo.py](entrenar_modelo.py) | Entrena el modelo LSTM para señas estáticas. Acepta `--modalidad manos`, `rostro` o `ambos`. Guarda el modelo en `modelo/`. |
| [testear_modelo.py](testear_modelo.py) | Prueba en tiempo real: carga el modelo LSTM y muestra el reconocimiento en vivo con la cámara. |
| [guardar_semilla.py](guardar_semilla.py) | Gestión de versiones de modelos: guarda, compara y restaura versiones (nueva vs. aprobada). Útil para no perder un modelo que ya funcionaba bien. |

### Carpetas principales

| Carpeta | Contenido |
|---|---|
| [dataset/](dataset/) | Muestras grabadas de señas estáticas (archivos `.npy` por seña). Generado por `recolector_datos.py`. |
| [modelo/](modelo/) | Modelos entrenados: archivos `.h5`, configuraciones `.json` y clases `.txt`. Generado por `entrenar_modelo.py`. |
| [semillas/](semillas/) | Registro de versiones de modelos guardados. Gestionado por `guardar_semilla.py`. |

### Archivos de configuración

| Archivo | Descripción |
|---|---|
| [requirements.txt](requirements.txt) | Lista de dependencias de Python con versiones exactas. |
| [dataset/senas_metadata.json](dataset/senas_metadata.json) | Registro de todas las señas estáticas del sistema (tipo, modalidad, ruta). |
| [modelo/config_estatica_manos.json](modelo/config_estatica_manos.json) | Configuración del modelo de manos: clases, tamaño de features, pesos. |
| [modelo/config_estatica_rostro.json](modelo/config_estatica_rostro.json) | Configuración del modelo de rostro. |

---

## Estructura del Proyecto

```
ml/estatico/
├── README.md
├── requirements.txt
├── .python-version
│
├── handly_utils.py             # Funciones compartidas (núcleo)
├── geometria_avanzada.py        # Dependencia interna (geometría/DTW)
├── recolector_datos.py          # Captura de datos con la cámara
├── entrenar_modelo.py           # Entrenamiento LSTM
├── testear_modelo.py            # Prueba en tiempo real
├── guardar_semilla.py           # Versionado de modelos
│
├── dataset/
│   ├── senas_metadata.json
│   └── estatica/
│       ├── manos/               # Letras (letra_a, letra_b, ...)
│       └── rostro/               # Expresiones (alegre, triste, ...)
│
├── modelo/                       # Modelos entrenados
│   ├── modelo_estatica_manos.h5
│   ├── modelo_estatica_rostro.h5
│   ├── config_estatica_*.json
│   ├── clases_estatica_*.txt
│   └── curvas_estatica_*.png
│
└── semillas/                      # Versiones guardadas de modelos
    └── registro.json
```

Los modelos listos para la app web se exportan a TensorFlow.js en:

- `frontend/public/tfjs_model/`
- `frontend/public/tfjs_model_rostro/`


---

## Preguntas Frecuentes

**¿Debo ejecutar `entrenar_modelo.py` cada vez?**
No. Si ya hay modelos en `modelo/` y no agregaste señas nuevas, puedes ir directo a `testear_modelo.py`.

**¿Qué pasa si la cámara no se detecta?**
OpenCV usa el índice `0` por defecto. Si tienes varias cámaras, puede que necesites cambiar el índice en el código o probar con otro puerto USB.

**¿Por qué `recolector_datos.py` y `testear_modelo.py` muestran una opción "Dinámica"?**
Esos scripts vienen del proyecto original Handly (que también soporta señas
dinámicas con DTW). Esta versión recortada solo trae el dataset y los
modelos **estáticos**, así que esa opción no tendrá datos — usa siempre
las opciones de señas **estáticas**.

---

## Licencia

MIT — libre para uso educativo y académico.
