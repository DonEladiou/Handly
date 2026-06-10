# Funcionamiento del proyecto

Documento técnico que explica **cómo está armado el sistema por dentro**: el flujo de
datos completo (de video a porcentaje de acierto), el rol de cada módulo y el
funcionamiento de la app web. Para instrucciones de uso paso a paso, ver
[README.md](README.md).

---

## 1. Visión general

El proyecto tiene dos formas de uso, ambas construidas sobre el mismo "motor":

| Modo | Entrada | Script principal |
|------|---------|-------------------|
| **CLI / escritorio** | webcam local vía OpenCV | [practicar.py](practicar.py) |
| **Web** | cámara del navegador vía WebSocket | [servidor.py](servidor.py) + [static/index.html](static/index.html) |

Ambos modos comparten:

- el mismo **dataset de referencia** (`data/cache.pkl`), generado por
  [preparar_dataset.py](preparar_dataset.py);
- la misma **lógica de comparación** (DTW + scoring) en [utils/dtw.py](utils/dtw.py)
  y los modelos de [models/](models/);
- el mismo **pipeline de extracción de landmarks** con MediaPipe Holistic
  ([utils/mediapipe_utils.py](utils/mediapipe_utils.py),
  [utils/landmark_utils.py](utils/landmark_utils.py)).

---

## 2. Pipeline de datos (offline)

```
data/videos/<seña>/<seña>-N.mp4
        │  (capturar_sena.py graba estos videos con la webcam)
        ▼
preparar_dataset.py
        │
        ├─ load_dataset()            → utils/dataset_utils.py
        │     detecta videos nuevos y llama a
        │     save_landmarks_from_video() → utils/landmark_utils.py
        │     que corre MediaPipe Holistic frame a frame y guarda
        │     pose / mano izquierda / mano derecha en .pickle:
        │     data/dataset/<seña>/<seña>-N/{pose,lh,rh}_<seña>-N.pickle
        │
        ├─ load_reference_signs()    → construye un SignModel por video
        │     y arma un DataFrame (name, sign_model, distance)
        │
        └─ calibrate_reference_baselines() → utils/dtw.py
              calcula, por cada seña, la distancia DTW promedio entre
              sus propias repeticiones (= "100%" de referencia)
        │
        ▼
data/cache.pkl  =  { reference_signs, reference_baselines }
```

`data/cache.pkl` es el único artefacto que consumen `practicar.py` y `servidor.py`.
Solo hace falta regenerarlo cuando se agregan o modifican videos en `data/videos/`.

---

## 3. Representación de una seña (`models/`)

Cada video (de referencia o grabado en vivo) se convierte en un **`SignModel`**
([models/sign_model.py](models/sign_model.py)), que para cada mano (izquierda/derecha)
guarda dos secuencias paralelas, una por cada frame en que la mano es visible:

- **`xh_embedding` (forma de la mano)** — generado por
  [models/hand_model.py](models/hand_model.py): vector de **441 ángulos**
  (21 conexiones × 21 conexiones) entre los segmentos de la mano. Es invariante a
  posición, escala y orientación → describe **qué gesto** hacen los dedos.

- **`xh_trajectory` (trayectoria)** — generado por
  [models/pose_model.py](models/pose_model.py): posición de la muñeca relativa al
  hombro, escalada por la longitud hombro-codo. Describe **dónde** está la mano y
  **cómo se mueve** en el espacio (ej. ola horizontal a la altura de la cara vs.
  vertical a la altura de la cabeza, aunque la forma de la mano sea idéntica).

`extract_landmarks()` ([utils/landmark_utils.py](utils/landmark_utils.py)) es el punto
de entrada: toma el `results` que devuelve MediaPipe Holistic para un frame y
devuelve `(pose, left_hand, right_hand)` como listas planas (ceros si esa parte no
fue detectada en ese frame).

---

## 4. Comparación (DTW) y scoring (`utils/dtw.py`)

### 4.1 Distancia entre dos señas — `sign_distance()`

Para cada mano presente en ambas señas, se suman dos distancias DTW normalizadas
(ver `_normalized_dtw_distance`, que divide por nº de frames y `sqrt(nº dimensiones)`
para que la forma de 441 dims y la trayectoria de 3 dims pesen de forma comparable):

```
distancia = DTW(forma_a, forma_b) + DTW(trayectoria_a, trayectoria_b)
```

Si el intento grabado no tiene las mismas manos visibles que una referencia
(ej. la referencia usa ambas manos pero el intento solo una), la distancia contra
esa referencia es `inf` (se descarta).

### 4.2 Calibración — `calibrate_reference_baselines()`

Por cada seña del dataset, calcula la distancia promedio entre **todas las parejas**
de sus propios videos de referencia. Ese valor es el "100%": lo que se espera que
varíe entre dos ejecuciones correctas de la misma persona/ángulos distintos.
Si una seña tiene un solo video de referencia, su baseline es `None` (se reconoce
pero no se puede calificar).

### 4.3 Distancia → porcentaje — `distance_to_score()`

```
distancia == baseline           → 100%
distancia == tolerance * baseline → 0%
valores intermedios             → interpolación lineal
```

`tolerance` por defecto es `DEFAULT_TOLERANCE = 2.5` (ajustable en
[utils/dtw.py](utils/dtw.py)). El servidor web usa `tolerance=5.0` para compensar
que los frames JPEG comprimidos del navegador dan distancias algo mayores que la
cámara directa.

---

## 5. Lógica de evaluación (`sign_recorder.py`)

`SignRecorder` es el cerebro que usa `practicar.py` (modo CLI). Su flujo, al
completar una grabación de `seq_len` frames (50 por defecto):

1. **`_reject_if_not_a_sign_attempt()`** — filtros anti-falso-positivo (objetivo 3):
   - **`NO_HANDS_DETECTED`**: ninguna mano visible en toda la grabación.
   - **`NO_MOVEMENT_DETECTED`**: el desplazamiento acumulado de la muñeca es menor a
     `MIN_TRAJECTORY_MOVEMENT = 0.5` largos de brazo (quietud, rascarse la cara,
     gesto a medias).

2. **`dtw_distances()`** — calcula la distancia contra **todas** las señas de
   referencia y ordena el DataFrame por distancia ascendente.

3. **`_compute_all_scores()`** — para cada seña del dataset calcula un score 0-100%:
   ```
   score = absolute_score(distancia_baseline) × competition × clarity
   ```
   - **`competition`** = `(d_best / d_seña) ** 2` → penaliza señas que no son la
     más cercana al intento.
   - **`clarity`** = qué tan claramente gana la mejor seña sobre la segunda
     (gap=1.0 → clarity=0.70; gap≥1.5 → clarity=1.00). Si hay ambigüedad entre
     dos señas, todos los scores bajan.

4. **`_describe_prediction()`** — votación + decisión final (objetivo 1):
   - Toma las **5 señas más cercanas** (`batch_size=5`).
   - Si la seña más frecuente no aparece en ≥ 50% del batch (`vote_threshold`),
     devuelve **`SIGN_NOT_RECOGNIZED`** ("Seña no reconocida").
   - Si su score es `0`, también se reporta como no reconocida.
   - Si no hay baseline (seña con un solo video de referencia), se devuelve solo
     el nombre, sin porcentaje.
   - En caso normal: `"<seña> - <score>%"`.

`practicar.py` llama a `sign_recorder.record()` al presionar `r`, acumula frames en
`process_results()` y muestra el resultado vía `WebcamManager`
([webcam_manager.py](webcam_manager.py)), que dibuja los landmarks, el texto del
resultado y un "scoreboard" con el score de cada seña del dataset.

---

## 6. Aplicación web ([servidor.py](servidor.py))

Es un servidor **FastAPI** que sirve [static/index.html](static/index.html) y expone:

- **`GET /signos`** → lista de nombres de señas disponibles (desde
  `reference_signs`), para poblar las tarjetas en la interfaz.
- **`WS /ws`** → canal en tiempo real para evaluar la cámara del navegador.

### 6.1 Protocolo WebSocket — bucle cerrado, sin fps fijo

El cliente abre un WebSocket. Mientras no hay una grabación en curso, **no se
manda nada**: la cámara solo se usa para mostrar el preview en el `<video>`. Al
terminar la cuenta regresiva (ver 6.3), el cliente manda un frame con `start: true`:

```json
{ "sign": "Hola", "frame": "data:image/jpeg;base64,....", "start": true }
```

El servidor responde a cada frame:

```json
{ "score": null, "recording": true, "progress": 2 }
```

Mientras `recording` sea `true`, el cliente manda inmediatamente el siguiente
frame (`start: false`) apenas recibe la respuesta — es decir, **espera la
respuesta antes de mandar el siguiente frame**, en vez de usar un `setInterval`
con un fps fijo. Esto hace que la captura corra tan rápido como el servidor
pueda procesar cada frame con MediaPipe Holistic, igual que el `while
cap.isOpened()` de `practicar.py` (que tampoco está limitado a un fps fijo: va
tan rápido como `cap.read()` + `holistic.process()` lo permitan). Cuando
`recording` pasa a `false`, esa misma respuesta trae el `score` final y el
cliente deja de mandar frames.

### 6.2 Misma fidelidad que `practicar.py`: `SignRecorder` reutilizado tal cual

`servidor.py` **no reimplementa** la lógica de evaluación: crea una instancia de
`SignRecorder` ([sign_recorder.py](sign_recorder.py)) — la misma clase que usa
`practicar.py` — por cada conexión WebSocket, con una copia propia de
`reference_signs` para que dos clientes simultáneos no se pisen la columna
`distance`. Esto garantiza:

- mismo `seq_len = 50` para la grabación a evaluar;
- mismo `tolerance = 2.5` (`DEFAULT_TOLERANCE` de [utils/dtw.py](utils/dtw.py));
- mismos filtros de rechazo `_reject_if_not_a_sign_attempt`
  (`NO_HANDS_DETECTED`, `NO_MOVEMENT_DETECTED`);
- misma votación/umbral de `_describe_prediction` (5 más cercanas, 50%) reflejada
  en `last_scores`.

Es decir: el resultado para una grabación de 50 frames es **exactamente** el que
produciría `practicar.py` con esos mismos frames.

### 6.3 Botón "Grabar seña" + cuenta regresiva

A diferencia del CLI (donde el usuario presiona `r` y graba al toque), en la web
el usuario hace clic en **"Grabar seña"**:

1. El frontend muestra una cuenta regresiva de 3 segundos sobre la cámara
   (`countdown-overlay`), igual que [capturar_sena.py](capturar_sena.py) antes de
   grabar un video de referencia. Durante la cuenta regresiva no se manda nada
   al servidor.
2. Al llegar a 0, manda el primer frame con `start: true`. El servidor llama a
   `sign_recorder.record()` (equivalente a presionar `r`) y empieza a acumular
   frames vía `process_results()` hasta `seq_len = 50`.
3. Si el usuario cambia de seña activa mientras no está grabando, se reinicia el
   estado del `SignRecorder` (`is_recording`, `recorded_results`, `last_scores`).
   No se puede cambiar de seña mientras hay una captura en curso.

`progress` (0-100%) = `len(recorded_results) / seq_len`, usado en el frontend
para la barra "Grabando...%". El `score` final es
`sign_recorder.last_scores.get(sign_name)` — `None` si el intento fue
rechazado/no reconocido (el frontend lo muestra como 0%).

### 6.4 Frontend ([static/index.html](static/index.html))

Interfaz de una sola página, sin frameworks:

- Pide acceso a la cámara con `getUserMedia` y la muestra en un `<video>`.
- Carga las señas disponibles desde `/signos` y crea una tarjeta (`sign-card`) por
  cada una, con su propia barra de progreso/score.
- Al hacer clic en una tarjeta, esa seña pasa a ser la "activa": se abre/usa el
  WebSocket y empieza a enviarse un frame (capturado del `<video>` a un `<canvas>`
  oculto, codificado como JPEG base64) cada 100 ms.
- Con cada mensaje del servidor:
  - actualiza la barra de "Grabando…%" (`progress`/`recording`);
  - cuando una grabación termina (`recording` pasa de `true` a `false`), muestra el
    `score` recibido en la barra principal y en la tarjeta de la seña activa;
  - si el score es ≥ 70%, muestra el badge "¡Correcto! ✓" durante 2.5 s.
- Si el WebSocket se cierra, reintenta la conexión cada 1.2 s.

---

## 7. Resumen de módulos

```
capturar_sena.py       Graba videos de referencia (data/videos/<seña>/<seña>-N.mp4)
preparar_dataset.py    Genera data/cache.pkl a partir de data/videos/
practicar.py           App de escritorio (OpenCV) que usa SignRecorder
servidor.py            App web (FastAPI + WebSocket) que reutiliza la misma lógica
sign_recorder.py       Filtros anti-falso-positivo, DTW, scoring y votación (modo CLI)
webcam_manager.py      Dibuja landmarks, resultado y scoreboard en la ventana OpenCV

models/
  hand_model.py         Vector de 441 ángulos = forma de la mano
  pose_model.py         Posición normalizada de la muñeca = trayectoria
  sign_model.py         Une forma + trayectoria por mano para una seña completa

utils/
  mediapipe_utils.py     Wrapper de MediaPipe Holistic (BGR↔RGB, draw_landmarks)
  landmark_utils.py      extract_landmarks() y extracción/guardado de .pickle
  dataset_utils.py       Carga videos nuevos y construye el DataFrame de referencia
  dtw.py                 Distancia DTW combinada, calibración y conversión a %

data/
  videos/      .mp4 de referencia, organizados por seña (entrada de preparar_dataset.py)
  dataset/     landmarks .pickle por video (generado, intermedio)
  cache.pkl    reference_signs + reference_baselines (generado, consumido por las apps)

static/
  index.html   Frontend de la app web
```
