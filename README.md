# Entrenador Virtual de Lengua de Señas (dinámica)

![License: MIT](https://img.shields.io/badge/license-MIT-green)

Entrenador personal para practicar lengua de señas dinámica (señas con movimiento),
construido sobre **MediaPipe** (extracción de landmarks) y **Dynamic Time Warping**
(comparación de secuencias). Cubre tres objetivos:

1. **Reconocer** – identifica automáticamente qué seña se está haciendo frente a la cámara.
2. **Calificar** – da una nota de 0% a 100% qué tan bien se ejecutó el movimiento.
3. **No dejarse engañar** – ignora quietud, gestos parciales o movimientos sin intención
   (rascarse la cara, manos fuera de cuadro, etc.) en lugar de regalar una nota.

![](example.gif)

---

## 1. Instalar dependencias

```
pip install -r requirements.txt
```

---

## 2. Flujo de trabajo

### Paso 1 — Grabar tus señas de referencia

```
python capturar_sena.py <nombre_de_la_seña>
```

Ejemplos:
```
python capturar_sena.py Hola
python capturar_sena.py Gracias
python capturar_sena.py Por favor
```

- Presiona `r` para iniciar una cuenta regresiva de 3 s y grabar.
- Presiona `q` para terminar.
- Los videos quedan guardados en `data/videos/<nombre>/`.

> **Importante para la calificación**: graba **al menos 2-3 repeticiones por seña**
> (idealmente más, y de distintos ángulos o personas). El sistema usa esas repeticiones
> para calibrar automáticamente qué tan exigente es la nota de 0% a 100%.
> Con una sola referencia, la seña se reconocerá pero no se podrá calificar.

La estructura de `data/videos/` debe quedar así:
```
data/
└── videos/
    ├── Hola/
    │   ├── Hola-1.mp4
    │   ├── Hola-2.mp4
    │   └── Hola-3.mp4
    ├── Gracias/
    │   ├── Gracias-1.mp4
    │   └── Gracias-2.mp4
    └── ...
```

---

### Paso 2 — Preparar el dataset

```
python preparar_dataset.py
```

Extrae los landmarks de los videos nuevos, construye los modelos de referencia y guarda
todo en `data/cache.pkl`. Solo es necesario correrlo cuando agregas o modificas videos.

---

### Paso 3 — Practicar

```
python practicar.py
```

- Presiona `r` para grabar tu intento (50 frames por defecto).
- El resultado aparece en pantalla: `Hola - 87%`, o un mensaje de rechazo si el
  sistema decide ignorar el intento.
- Presiona `q` para salir.

---

## 3. Cómo funciona

### Reconocimiento (objetivo 1)

- **Extracción de landmarks**: MediaPipe Holistic detecta, frame a frame, los keypoints
  de manos y pose (hombros/codos/muñecas) — [utils/landmark_utils.py](utils/landmark_utils.py)
- **Forma de la mano** (`HandModel`): vector de 441 ángulos entre las conexiones de la
  mano, invariante a posición/escala/orientación — describe *qué gesto* se hace con los dedos.
- **Trayectoria** (`PoseModel`): posición de la muñeca relativa al hombro, escalada por
  el largo del brazo — describe *dónde* está la mano y *cómo se mueve* en el espacio.
- **`SignModel`**: guarda, para cada mano, la secuencia de vectores de forma y la
  secuencia de posiciones de trayectoria a lo largo de la grabación.
- **DTW combinado**: distancia DTW de la forma + distancia DTW de la trayectoria,
  ambas normalizadas para que ninguna domine — [utils/dtw.py](utils/dtw.py)
- **Votación**: de las 5 señas más cercanas, al menos el 50% debe coincidir en nombre
  para aceptar la predicción — [sign_recorder.py](sign_recorder.py)

### Calificación de 0% a 100% (objetivo 2)

`preparar_dataset.py` calcula, para cada seña, la distancia DTW promedio entre sus
propias repeticiones de referencia — eso define el "100%". Si el intento queda a más
de 2.5 veces esa distancia, la nota es 0%. Los valores intermedios se interpolan.

Para ajustar la exigencia, modifica `DEFAULT_TOLERANCE` en [utils/dtw.py](utils/dtw.py)
(más alto = más permisivo).

### Filtros anti-falso-positivo (objetivo 3)

Antes de calificar, [sign_recorder.py](sign_recorder.py) descarta los intentos que no
parecen una seña real:

1. **Manos no detectadas**: ninguna mano visible durante la grabación.
2. **Sin movimiento**: el recorrido total de la muñeca no supera 0.5 largos de brazo
   (quietud, rascarse la cara, gesto a medias). Ajusta `MIN_TRAJECTORY_MOVEMENT` en
   [sign_recorder.py](sign_recorder.py) si el filtro es muy laxo o muy estricto.
3. **Seña no reconocida**: la votación no es suficientemente consistente, o la mejor
   coincidencia da 0% — se responde "Seña no reconocida" en lugar de forzar un resultado.

---

## 4. Estructura de archivos

```
├── capturar_sena.py       ← grabar nuevos videos de referencia con la cámara
├── preparar_dataset.py    ← procesar videos y generar data/cache.pkl
├── practicar.py           ← app principal para practicar
│
├── sign_recorder.py       ← lógica de grabación, DTW y calificación
├── webcam_manager.py      ← visualización de landmarks y resultados
│
├── models/
│   ├── sign_model.py      ← representa una seña como secuencia de landmarks
│   ├── hand_model.py      ← vector de forma de la mano (441 ángulos)
│   └── pose_model.py      ← posición normalizada de la muñeca
│
├── utils/
│   ├── mediapipe_utils.py ← conversión de frame y detección con MediaPipe
│   ├── landmark_utils.py  ← extracción y guardado de landmarks por frame
│   ├── dataset_utils.py   ← carga de videos y construcción del DataFrame de referencia
│   └── dtw.py             ← DTW, calibración de baselines y conversión a porcentaje
│
└── data/
    ├── videos/            ← videos .mp4 organizados por seña (entrada)
    ├── dataset/           ← landmarks .pickle extraídos por video (generado)
    └── cache.pkl          ← modelos de referencia listos para usar (generado)
```

---

## Referencias

- [Pham Chinh Huu, Le Quoc Khanh, Le Thanh Ha — Human Action Recognition Using Dynamic Time Warping and Voting Algorithm](https://www.researchgate.net/publication/290440452)
- [MediaPipe — Pose classification](https://google.github.io/mediapipe/solutions/pose_classification.html)
- Base original: https://www.sicara.ai/blog/sign-language-recognition-using-mediapipe
