"""
Handly — Tester / Práctica LSCh

Punto de entrada único para probar el reconocimiento de una seña, sea cual sea
su tipo:

  Estática   Carga el modelo LSTM de señas estáticas (manos / rostro / ambos),
             aplica el mismo hard masking y feature weighting que el
             entrenamiento, y predice en vivo con debouncing.
  Dinámica   Carga la "seña de oro" (plantilla) de una seña dinámica de manos
             desde maestras/<nombre>.npy y compara la secuencia capturada en
             vivo contra ella vía distancia DTW de ángulos articulares (ver
             geometria_avanzada.py) — sin red neuronal.

Estos dos flujos usan enfoques deliberadamente distintos (clasificación vs.
comparación de plantilla) y NO deben fusionarse — ver CLAUDE.md.

Uso:
    python testear_modelo.py

Controles en la ventana:
    Q / ESC  →  salir
"""

import cv2
import mediapipe as mp
import numpy as np
import os
import sys
import json
import tensorflow as tf
from collections import deque

from handly_utils import (
    extraer_landmarks, aplicar_mascara, aplicar_weighting,
    SEQUENCE_LENGTH,
)
from geometria_avanzada import extraer_features_dinamicas, normalizar_secuencia_dinamica, calcular_dtw

# ─── Rutas ────────────────────────────────────────────────────────────────────
MODELO_DIR   = "modelo"
MAESTRAS_DIR = "maestras"
DATASET_DIN  = os.path.join("dataset", "dinamica", "manos")
CALIB_JSON   = os.path.join(MODELO_DIR, "calibracion_dinamica.json")

# ─── Parámetros de detección ──────────────────────────────────────────────────
CONFIDENCE       = 0.7
UMBRAL_EXITO     = 0.85
DEBOUNCE_FRAMES  = 8
MODO_ESPEJO      = True
TOLERANCIA_DIN   = 2.5   # mismo valor que en calibracion_dinamica.json

# ─── Colores (BGR) ────────────────────────────────────────────────────────────
COLOR_VERDE    = (100, 220, 100)
COLOR_AMARILLO = (60,  210, 230)
COLOR_TEXTO    = (220, 230, 255)
COLOR_BARRA_BG = (55,  55,  55)
COLOR_EXITO    = (80,  220, 130)

# ─── MediaPipe ────────────────────────────────────────────────────────────────
mp_hands   = mp.solutions.hands
mp_face    = mp.solutions.face_mesh
mp_drawing = mp.solutions.drawing_utils
mp_styles  = mp.solutions.drawing_styles

_FACE_TESS = mp_drawing.DrawingSpec(color=(60, 160, 80),  thickness=1, circle_radius=0)
_FACE_DOT  = mp_drawing.DrawingSpec(color=(0, 220, 180),  thickness=1, circle_radius=1)
_FACE_CONN = mp_drawing.DrawingSpec(color=(0, 170, 255),  thickness=1, circle_radius=0)


# ─── Carga de modelo y configuración ──────────────────────────────────────────

def cargar_modelo_y_config(tipo: str, modalidad: str) -> tuple:
    """
    Carga el modelo .h5 y su config.json correspondiente.
    Busca primero modelo_{tipo}_{modalidad}.h5, luego modelo_{tipo}.h5.
    Retorna (modelo, clases, config_dict).
    """
    # Buscar modelo específico de modalidad primero, luego el genérico
    candidatos = [f"_{modalidad}", ""] if modalidad else [""]
    modelo_file = config_file = None
    for sufijo in candidatos:
        mf = os.path.join(MODELO_DIR, f"modelo_{tipo}{sufijo}.h5")
        cf = os.path.join(MODELO_DIR, f"config_{tipo}{sufijo}.json")
        if os.path.isfile(mf) and os.path.isfile(cf):
            modelo_file, config_file = mf, cf
            break

    if modelo_file is None:
        print(f"[ERROR] No se encontró modelo para tipo='{tipo}', modalidad='{modalidad}'.")
        print(f"        Ejecuta: python entrenar_modelo.py --tipo {tipo} --modalidad {modalidad}")
        sys.exit(1)

    print(f"Cargando {os.path.basename(modelo_file)}...", end=" ", flush=True)
    modelo = tf.keras.models.load_model(modelo_file)
    print("OK")

    with open(config_file, encoding="utf-8") as f:
        config = json.load(f)

    clases = config["clases"]
    print(f"Clases ({len(clases)}): {clases}")
    print(f"Hand weight: {config.get('hand_weight', 1.0)}x")

    return modelo, clases, config


# ─── Selección de tipo / modalidad ────────────────────────────────────────────

def elegir_tipo() -> tuple[str, str]:
    print()
    print("  ┌─────────────────────────────────────────────────────┐")
    print("  │  ¿Qué quieres probar?                               │")
    print("  ├─────────────────────────────────────────────────────┤")
    print("  │  [E]  Estática   — clasificación LSTM               │")
    print("  │       (manos / rostro / ambos)                      │")
    print("  │  [D]  Dinámica   — práctica vía plantilla + DTW     │")
    print("  │       (señas dinámicas de manos)                    │")
    print("  └─────────────────────────────────────────────────────┘")
    while True:
        r = input("  Elige (Enter = E): ").strip().upper()
        if r in ("", "E"): return "estatica", _menu_modalidad()
        if r == "D":       return "dinamica", ""
        print("  [!] Ingresa E o D.")


def _menu_modalidad() -> str:
    print()
    print("  ┌─────────────────────────────────────────────────────┐")
    print("  │  Modalidad                                          │")
    print("  ├─────────────────────────────────────────────────────┤")
    print("  │  [A]  Ambas  — cara y manos (weighting activo)     │")
    print("  │  [M]  Manos  — solo manos (cara ignorada)          │")
    print("  │  [C]  Cara   — solo cara (manos ignoradas)         │")
    print("  └─────────────────────────────────────────────────────┘")
    opciones = {"A": "ambos", "M": "manos", "C": "rostro"}
    while True:
        r = input("  Elige (Enter = A): ").strip().upper()
        if r == "":  return "ambos"
        if r in opciones: return opciones[r]
        print("  [!] Ingresa A, M o C.")


# ─── Panel de predicciones ────────────────────────────────────────────────────

PANEL_W = 260

def dibujar_panel(frame, clases, probabilidades, pred_idx,
                  exito, modalidad, hand_weight,
                  estado_secundario=None):
    """
    estado_secundario: ("Estab", debounce_count, DEBOUNCE_FRAMES, COLOR_VERDE) o None.
    """
    h, w = frame.shape[:2]
    px       = 10
    barra_w  = PANEL_W - 40
    barra_h  = 16
    espaciado = 44

    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (PANEL_W, h), (15, 15, 15), -1)
    cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)

    cv2.putText(frame, "PREDICCIONES", (px, 28),
                cv2.FONT_HERSHEY_SIMPLEX, 0.52, (150, 150, 150), 1)

    for i, (clase, prob) in enumerate(zip(clases, probabilidades)):
        y_base = 50 + i * espaciado
        es_top = i == pred_idx
        pct    = float(prob)

        if es_top and pct >= UMBRAL_EXITO:
            color_barra = COLOR_VERDE
        elif es_top:
            color_barra = COLOR_AMARILLO
        else:
            color_barra = (80, 80, 80)

        color_nombre = COLOR_TEXTO if es_top else (110, 110, 110)
        peso = 2 if es_top else 1
        cv2.putText(frame, clase.upper(), (px, y_base),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.50, color_nombre, peso)

        cv2.rectangle(frame, (px, y_base + 4),
                      (px + barra_w, y_base + 4 + barra_h), COLOR_BARRA_BG, -1)
        relleno = int(barra_w * pct)
        if relleno > 0:
            cv2.rectangle(frame, (px, y_base + 4),
                          (px + relleno, y_base + 4 + barra_h), color_barra, -1)
        cv2.putText(frame, f"{pct*100:.1f}%",
                    (px + barra_w + 4, y_base + 4 + barra_h - 1),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.44, color_nombre, 1)

    db_y = 50 + len(clases) * espaciado + 8
    if estado_secundario is not None:
        etiqueta, valor, maximo, color_sec = estado_secundario
        cv2.putText(frame, f"{etiqueta}: {valor}/{maximo}",
                    (px, db_y), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (140, 140, 140), 1)
        cv2.rectangle(frame, (px, db_y + 5), (px + barra_w, db_y + 14),
                      COLOR_BARRA_BG, -1)
        sec_fill = int(barra_w * valor / maximo) if maximo else 0
        if sec_fill > 0:
            cv2.rectangle(frame, (px, db_y + 5),
                          (px + sec_fill, db_y + 14), color_sec, -1)

    info_y  = db_y + 30
    mod_s   = {"manos": "MANOS (cara=0)", "rostro": "ROSTRO (manos=0)",
               "ambos": "AMBOS"}.get(modalidad, modalidad.upper())
    weight_s = f"  [W={hand_weight:.0f}x]" if modalidad == "ambos" and hand_weight != 1.0 else ""
    cv2.putText(frame, f"[EST] {mod_s}{weight_s}",
                (px, info_y), cv2.FONT_HERSHEY_SIMPLEX, 0.38,
                (60, 200, 120) if modalidad != "ambos" else (100, 180, 255), 1)

    if exito:
        txt = f"!SENA CORRECTA! {clases[pred_idx].upper()}"
        (tw, th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, 1.0, 3)
        video_cx = PANEL_W + (w - PANEL_W) // 2
        bx = video_cx - tw // 2
        by = h - 70
        cv2.rectangle(frame, (bx - 12, by - th - 12), (bx + tw + 12, by + 12),
                      (30, 100, 50), -1)
        cv2.putText(frame, txt, (bx, by),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, COLOR_EXITO, 3)


# ─── Bucle principal ──────────────────────────────────────────────────────────

def ejecutar(modelo, clases, modalidad: str, config: dict):
    hand_weight = config.get("hand_weight", 1.0)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[ERROR] No se pudo abrir la cámara.")
        sys.exit(1)

    # Predicción continua + debouncing por frames consecutivos
    debounce_count  = 0
    ultima_pred_idx = -1

    exito           = False
    exito_ticks     = 0
    probabilidades  = np.zeros(len(clases))
    pred_idx        = 0

    modo_label = f"EST | {modalidad.upper()}"
    TITULO = f"Handly — Tester  [{modo_label}]  (Q/ESC: salir)"

    print(f"\nCámara lista. Presiona Q o ESC para salir.\n")

    with mp_hands.Hands(
        model_complexity=1, max_num_hands=2,
        min_detection_confidence=CONFIDENCE,
        min_tracking_confidence=CONFIDENCE,
    ) as hands, mp_face.FaceMesh(
        max_num_faces=1, refine_landmarks=False,
        min_detection_confidence=CONFIDENCE,
        min_tracking_confidence=CONFIDENCE,
    ) as face_mesh:

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if MODO_ESPEJO:
                frame = cv2.flip(frame, 1)

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb.flags.writeable = False
            res_hands = hands.process(rgb)
            res_face  = face_mesh.process(rgb)
            rgb.flags.writeable = True

            vis = frame.copy()

            if modalidad != "manos" and res_face.multi_face_landmarks:
                for fl in res_face.multi_face_landmarks:
                    mp_drawing.draw_landmarks(vis, fl, mp_face.FACEMESH_TESSELATION,
                                              landmark_drawing_spec=None,
                                              connection_drawing_spec=_FACE_TESS)
                    mp_drawing.draw_landmarks(vis, fl, mp_face.FACEMESH_CONTOURS,
                                              landmark_drawing_spec=_FACE_DOT,
                                              connection_drawing_spec=_FACE_CONN)

            if modalidad != "rostro" and res_hands.multi_hand_landmarks:
                for hl in res_hands.multi_hand_landmarks:
                    mp_drawing.draw_landmarks(vis, hl, mp_hands.HAND_CONNECTIONS,
                                              mp_styles.get_default_hand_landmarks_style(),
                                              mp_styles.get_default_hand_connections_style())

            # ── Extraer, enmascarar y ponderar ─────────────────────────────────
            lm_raw = extraer_landmarks(res_hands, res_face)
            lm     = aplicar_mascara(lm_raw, modalidad)
            lm     = aplicar_weighting(lm, modalidad, hand_weight=hand_weight)

            # ── Inferencia: solo si hay landmarks relevantes para la modalidad ─
            # Sin esto, el vector de ceros (nada en cámara) puede clasificarse
            # con alta confianza como una letra cualquiera ("falso positivo").
            if modalidad == "manos":
                hay_deteccion = bool(res_hands.multi_hand_landmarks)
            elif modalidad == "rostro":
                hay_deteccion = bool(res_face.multi_face_landmarks)
            else:
                hay_deteccion = bool(res_hands.multi_hand_landmarks) and bool(res_face.multi_face_landmarks)

            if hay_deteccion:
                # Replica el frame 30 veces → el LSTM ve señal constante y acumula
                # certeza (igual que en el entrenamiento de estáticas).
                entrada = np.tile(lm, (SEQUENCE_LENGTH, 1))[np.newaxis].astype(np.float32)
                probs   = modelo.predict(entrada, verbose=0)[0]
                probabilidades = probs
                pred_idx       = int(np.argmax(probs))
                confianza      = float(probs[pred_idx])
            else:
                probabilidades = np.zeros(len(clases))
                pred_idx       = 0
                confianza      = 0.0

            if hay_deteccion and confianza >= UMBRAL_EXITO:
                if pred_idx == ultima_pred_idx:
                    debounce_count += 1
                else:
                    debounce_count  = 1
                    ultima_pred_idx = pred_idx
                if debounce_count >= DEBOUNCE_FRAMES:
                    exito          = True
                    exito_ticks    = 60
                    debounce_count = 0
            else:
                debounce_count  = 0
                ultima_pred_idx = -1

            estado_secundario = ("Estab", debounce_count, DEBOUNCE_FRAMES, COLOR_VERDE)

            if exito:
                exito_ticks -= 1
                if exito_ticks <= 0:
                    exito = False

            # ── Panel izquierdo ───────────────────────────────────────────────
            dibujar_panel(vis, clases, probabilidades, pred_idx,
                          exito, modalidad, hand_weight,
                          estado_secundario=estado_secundario)

            # ── HUD superior ──────────────────────────────────────────────────
            hud_x = PANEL_W + 10
            cv2.putText(vis, f"Buffer: {SEQUENCE_LENGTH}/{SEQUENCE_LENGTH}  [{modo_label}]",
                        (hud_x, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (180, 180, 180), 1)

            h_vis = vis.shape[0]
            cv2.rectangle(vis, (PANEL_W, h_vis - 26), (vis.shape[1], h_vis), (15, 15, 15), -1)
            cv2.putText(vis, "Q / ESC: salir",
                        (hud_x, h_vis - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (130, 130, 130), 1)

            cv2.imshow(TITULO, vis)

            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord("q")):
                break

    cap.release()
    cv2.destroyAllWindows()
    print("\nSesión de prueba finalizada.")


# ─── Práctica de señas dinámicas de manos (multi-referencia + DTW) ──────────────
# Compara la secuencia en vivo contra TODAS las referencias almacenadas en
# dataset/dinamica/manos/{nombre}/ y usa la distancia mínima como score.
# Si existe calibracion_dinamica.json, usa el baseline calibrado por seña para
# convertir la distancia en %; en caso contrario usa umbral fijo de respaldo.
#
# Las referencias están pre-normalizadas (delta de trayectoria vs. frame 0),
# igual que el intento en vivo se normaliza antes de comparar.

UMBRAL_MOVIMIENTO_DTW = 30.0  # recalibrado para vector 888D (era 2.0 con 42D)
_UMBRAL_FALLBACK_DTW  = 3.5   # fallback si no hay calibración
_TARGET_HEIGHT        = 600   # altura objetivo al redimensionar el frame


def _resize_frame(frame: np.ndarray) -> np.ndarray:
    h, w = frame.shape[:2]
    scale = _TARGET_HEIGHT / h
    return cv2.resize(frame, (int(w * scale), _TARGET_HEIGHT))


def _dibujar_scoreboard_din(frame: np.ndarray, scores: list) -> np.ndarray:
    """
    Scoreboard compacto abajo a la izquierda.
    scores: lista de (nombre, porcentaje) ordenada por score desc.
    """
    font      = cv2.FONT_HERSHEY_SIMPLEX
    scale     = 0.38
    thickness = 1
    line_h    = 14
    bar_h     = 7
    bar_w     = 85
    pad       = 5
    row_h     = line_h + bar_h + 4

    n = len(scores)
    box_w = bar_w + 105
    box_h = row_h * n + pad * 2

    h, w = frame.shape[:2]
    x1 = 8
    y1 = max(0, h - box_h - 8)
    x2 = min(x1 + box_w, w - 4)
    y2 = min(y1 + box_h, h)

    roi = frame[y1:y2, x1:x2]
    dark = np.zeros_like(roi)
    cv2.addWeighted(dark, 0.65, roi, 0.35, 0, roi)
    frame[y1:y2, x1:x2] = roi

    for i, (nombre, score) in enumerate(scores):
        base_y = y1 + pad + i * row_h
        if base_y + row_h > y2:
            break

        if score is None:
            color, score_s = (100, 100, 100), "--"
        elif score >= 80:
            color, score_s = (80, 220, 80),  f"{score:.0f}%"
        elif score >= 50:
            color, score_s = (40, 220, 220), f"{score:.0f}%"
        else:
            color, score_s = (80, 80, 220),  f"{score:.0f}%"

        cv2.putText(frame, f"{nombre}: {score_s}",
                    (x1 + pad, base_y + line_h - 1),
                    font, scale, color, thickness, cv2.LINE_AA)

        y_bar = base_y + line_h + 1
        cv2.rectangle(frame, (x1 + pad, y_bar),
                      (x1 + pad + bar_w, y_bar + bar_h), (40, 40, 40), -1)
        if score and score > 0:
            lleno = int((min(score, 100) / 100.0) * bar_w)
            cv2.rectangle(frame, (x1 + pad, y_bar),
                          (x1 + pad + lleno, y_bar + bar_h), color, -1)

    return frame


def _cargar_calibracion_din() -> dict:
    """Carga calibracion_dinamica.json si existe, o devuelve dict vacío."""
    if os.path.isfile(CALIB_JSON):
        try:
            with open(CALIB_JSON, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def _cargar_referencias_din(nombre: str) -> list:
    """Carga todas las referencias .npy de dataset/dinamica/manos/{nombre}/."""
    ruta = os.path.join(DATASET_DIN, nombre)
    if not os.path.isdir(ruta):
        return []
    archivos = sorted([f for f in os.listdir(ruta) if f.endswith(".npy")])
    refs = []
    for arch in archivos:
        try:
            refs.append(np.load(os.path.join(ruta, arch)))
        except Exception:
            pass
    return refs


def _score_dinamico(distancia: float, baseline: float | None, tolerancia: float) -> float:
    """
    Convierte distancia DTW a % usando baseline calibrado (como Sign-Language-Recognition):
      distance == baseline          → 100%
      distance == tolerancia*baseline → 0%
    Si no hay baseline, usa umbral fijo de respaldo.
    """
    if baseline and baseline > 0:
        ratio = distancia / baseline
        score = 100.0 * (1.0 - (ratio - 1.0) / (tolerancia - 1.0))
    else:
        score = 100.0 * (1.0 - distancia / _UMBRAL_FALLBACK_DTW)
    return float(max(0.0, min(100.0, score)))


def _elegir_sena_dinamica() -> str | None:
    """Lista las señas disponibles y pide al usuario que elija."""
    if not os.path.isdir(DATASET_DIN):
        print(f"\n  [!] No hay datos dinámicos en '{DATASET_DIN}'.")
        print(f"      Ejecuta primero: python migrar_dinamicas.py")
        return None

    senas = sorted([
        d for d in os.listdir(DATASET_DIN)
        if os.path.isdir(os.path.join(DATASET_DIN, d))
    ])
    if not senas:
        print(f"\n  [!] No hay señas en '{DATASET_DIN}'.")
        return None

    print()
    print(f"  [0] TODAS  (modo competencia — todas las señas a la vez)")
    for i, s in enumerate(senas, 1):
        n = len([f for f in os.listdir(os.path.join(DATASET_DIN, s)) if f.endswith(".npy")])
        print(f"  [{i}] {s}  ({n} ref)")
    print()

    while True:
        entrada = input("  Numero o nombre (0 = TODAS): ").strip()
        if entrada == "0":
            return "_todas"
        if entrada.isdigit():
            idx = int(entrada) - 1
            if 0 <= idx < len(senas):
                return senas[idx]
        else:
            nombre = entrada.lower().replace(" ", "_")
            if nombre in senas:
                return nombre
        print("  [!] Seleccion invalida.")


def _practicar_todas():
    """Modo competencia: compara el buffer en vivo contra TODAS las senas a la vez."""
    if not os.path.isdir(MAESTRAS_DIR):
        print(f"\n  [ERROR] No hay medoides en '{MAESTRAS_DIR}/'.")
        return

    archivos = sorted([f for f in os.listdir(MAESTRAS_DIR) if f.endswith(".npy")])
    if not archivos:
        print(f"\n  [ERROR] No hay plantillas en '{MAESTRAS_DIR}/'.")
        return

    medoides = {}
    for arch in archivos:
        try:
            medoides[arch[:-4]] = np.load(os.path.join(MAESTRAS_DIR, arch))
        except Exception:
            pass

    calibracion  = _cargar_calibracion_din()
    signos_calib = calibracion.get("signos", {})
    tolerancia   = calibracion.get("tolerancia", TOLERANCIA_DIN)

    print(f"\n  [TODAS] {len(medoides)} senas cargadas  |  Q/ESC para salir\n")

    buffer_frames   = deque(maxlen=SEQUENCE_LENGTH)
    scores_actuales = {n: None for n in medoides}

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("  [ERROR] No se pudo abrir la camara.")
        return

    ventana = "Handly — Dinamica: TODAS"
    cv2.namedWindow(ventana, cv2.WINDOW_NORMAL)

    with mp_hands.Hands(
        model_complexity=1, max_num_hands=2,
        min_detection_confidence=CONFIDENCE,
        min_tracking_confidence=CONFIDENCE,
    ) as hands:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            if MODO_ESPEJO:
                frame = cv2.flip(frame, 1)

            rgb     = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)

            if results.multi_hand_landmarks:
                for hl in results.multi_hand_landmarks:
                    mp_drawing.draw_landmarks(frame, hl, mp_hands.HAND_CONNECTIONS)

            buffer_frames.append(extraer_features_dinamicas(results))

            if len(buffer_frames) == SEQUENCE_LENGTH:
                intento          = normalizar_secuencia_dinamica(np.array(buffer_frames))
                rango_movimiento = float(np.sum(np.ptp(intento, axis=0)))

                if rango_movimiento >= UMBRAL_MOVIMIENTO_DTW:
                    for nombre, medoid in medoides.items():
                        dist     = calcular_dtw(medoid, intento)
                        baseline = signos_calib.get(nombre, {}).get("baseline")
                        scores_actuales[nombre] = _score_dinamico(dist, baseline, tolerancia)
                else:
                    for nombre in medoides:
                        scores_actuales[nombre] = 0.0

            scores_ord = sorted(
                scores_actuales.items(),
                key=lambda x: (x[1] is None, -(x[1] or 0))
            )

            frame = _resize_frame(frame)

            cv2.putText(frame, "MODO COMPETENCIA  Q/ESC: salir",
                        (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 0), 1, cv2.LINE_AA)

            mejor_nombre, mejor_score = scores_ord[0] if scores_ord else ("--", None)
            if mejor_score and mejor_score > 40:
                color_m = (80, 220, 80) if mejor_score >= 80 else (40, 220, 220)
                cv2.putText(frame, f"Mejor: {mejor_nombre}  {mejor_score:.0f}%",
                            (10, 44), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color_m, 2, cv2.LINE_AA)

            frame = _dibujar_scoreboard_din(frame, scores_ord)

            cv2.imshow(ventana, frame)
            if cv2.waitKey(1) & 0xFF in (27, ord("q")):
                break

    cap.release()
    cv2.destroyAllWindows()
    print("\n  Sesion finalizada.")


def practicar_dinamica():
    nombre = _elegir_sena_dinamica()
    if not nombre:
        return

    if nombre == "_todas":
        _practicar_todas()
        return

    referencias = _cargar_referencias_din(nombre)
    if not referencias:
        print(f"\n  [ERROR] Sin referencias para '{nombre}'.")
        print(f"          Ejecuta: python migrar_dinamicas.py")
        return

    calibracion = _cargar_calibracion_din()
    info_signo  = calibracion.get("signos", {}).get(nombre, {})
    baseline    = info_signo.get("baseline")
    tolerancia  = calibracion.get("tolerancia", TOLERANCIA_DIN)

    fuente = "baseline calibrado" if baseline else "umbral fijo"
    print(f"\n  [CARGADO] '{nombre}' — {len(referencias)} ref(s)  |  scoring: {fuente}")
    print(f"  Camara lista. Q / ESC para salir.\n")

    buffer_frames = deque(maxlen=SEQUENCE_LENGTH)
    porcentaje    = 0.0
    veredicto     = "LLENANDO MEMORIA..."

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("  [ERROR] No se pudo abrir la camara.")
        return

    ventana = f"Handly — Dinamica: {nombre}"
    cv2.namedWindow(ventana, cv2.WINDOW_NORMAL)

    with mp_hands.Hands(
        model_complexity=1, max_num_hands=2,
        min_detection_confidence=CONFIDENCE,
        min_tracking_confidence=CONFIDENCE,
    ) as hands:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            if MODO_ESPEJO:
                frame = cv2.flip(frame, 1)

            rgb     = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)

            if results.multi_hand_landmarks:
                for hl in results.multi_hand_landmarks:
                    mp_drawing.draw_landmarks(frame, hl, mp_hands.HAND_CONNECTIONS)

            buffer_frames.append(extraer_features_dinamicas(results))

            if len(buffer_frames) == SEQUENCE_LENGTH:
                intento          = normalizar_secuencia_dinamica(np.array(buffer_frames))
                rango_movimiento = float(np.sum(np.ptp(intento, axis=0)))

                if rango_movimiento < UMBRAL_MOVIMIENTO_DTW:
                    porcentaje = 0.0
                    veredicto  = "ESPERANDO MOVIMIENTO..."
                else:
                    distancias = [calcular_dtw(ref, intento) for ref in referencias]
                    dist_min   = float(min(distancias))
                    porcentaje = _score_dinamico(dist_min, baseline, tolerancia)
                    veredicto  = ("EXCELENTE!" if porcentaje >= 80
                                  else "ACEPTABLE" if porcentaje >= 50
                                  else "INCORRECTO")

            frame = _resize_frame(frame)

            cv2.putText(frame, nombre.upper(),
                        (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2, cv2.LINE_AA)
            cv2.putText(frame, f"{len(referencias)} refs  Q/ESC: salir",
                        (10, 48), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1, cv2.LINE_AA)

            if veredicto not in ("LLENANDO MEMORIA...", "ESPERANDO MOVIMIENTO..."):
                color_v = ((80, 220, 80)  if porcentaje >= 80
                           else (40, 220, 220) if porcentaje >= 50
                           else (80, 80, 220))
                cv2.putText(frame, veredicto,
                            (10, 76), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color_v, 2, cv2.LINE_AA)
            elif veredicto == "ESPERANDO MOVIMIENTO...":
                cv2.putText(frame, veredicto,
                            (10, 76), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (80, 80, 220), 1, cv2.LINE_AA)

            frame = _dibujar_scoreboard_din(frame, [(nombre, porcentaje)])

            cv2.imshow(ventana, frame)
            if cv2.waitKey(1) & 0xFF in (27, ord("q")):
                break

    cap.release()
    cv2.destroyAllWindows()
    print("\n  Sesion de practica finalizada.")


# ─── Punto de entrada ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    tipo, modalidad = elegir_tipo()

    if tipo == "dinamica":
        practicar_dinamica()
        sys.exit(0)

    modelo, clases, conf = cargar_modelo_y_config(tipo, modalidad)
    ejecutar(modelo, clases, modalidad, conf)
