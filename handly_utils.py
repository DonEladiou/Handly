"""
handly_utils.py — Funciones y constantes compartidas entre scripts de Handly.
Importar desde recolector_datos, entrenar_modelo y testear_modelo.
"""

import numpy as np

# ─── Indices de landmarks faciales discriminativos ────────────────────────────
# Solo cejas, ojos, boca, nariz y mejillas (111 de los 468 totales de Face Mesh).
# Reduce ruido: el 76% restante de landmarks es estático entre señas faciales.
FACE_KEY_INDICES = [
    # Ceja izquierda (10 pts)
    70, 63, 105, 66, 107, 55, 65, 52, 53, 46,
    # Ceja derecha (10 pts)
    300, 293, 334, 296, 336, 285, 295, 282, 283, 276,
    # Ojo izquierdo (16 pts)
    33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246,
    # Ojo derecho (16 pts)
    362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398,
    # Labios exteriores (20 pts)
    61, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185, 91, 146, 76,
    # Labios interiores (20 pts)
    78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191,
    # Nariz (11 pts)
    1, 2, 98, 327, 168, 197, 195, 5, 4, 48, 278,
    # Mejillas (8 pts)
    116, 123, 147, 213, 345, 352, 376, 433,
]
_FACE_KEY_FEATURES = len(FACE_KEY_INDICES) * 3   # 333 — slots usados en el bloque de cara
_NARIZ_POS         = FACE_KEY_INDICES.index(1)    # punta de nariz → origen de normalización
_OJO_IZQ_POS       = FACE_KEY_INDICES.index(33)   # distancia interpupilar para escala
_OJO_DER_POS       = FACE_KEY_INDICES.index(263)

# ─── Constantes de features ───────────────────────────────────────────────────
FACE_LANDMARKS = 468 * 3    # 1404  — tamaño del bloque de cara en el vector
HAND_LANDMARKS = 21 * 3     # 63
FEATURE_SIZE   = 1530       # FACE + mano_izq + mano_der  (sin cambios)
FACE_END       = FACE_LANDMARKS   # índice donde terminan los datos de cara

SEQUENCE_LENGTH = 30


# ─── Normalización de manos ───────────────────────────────────────────────────
_MUNECA_IDX    = 0   # landmark de la muñeca — origen de normalización
_MCP_MEDIO_IDX = 9   # nudillo (MCP) del dedo medio — referencia de tamaño de mano

def normalizar_mano(coords: np.ndarray) -> np.ndarray:
    """
    Centra los 21 landmarks de una mano en la muñeca y escala por la distancia
    muñeca→nudillo medio — mismo principio que la normalización facial (centrar
    en la nariz, escalar por distancia interpupilar). Vuelve el vector
    invariante a la posición en pantalla y a la distancia a la cámara, forzando
    al modelo a aprender la FORMA y el movimiento relativo de la mano (la seña
    real) en vez de su trayectoria absoluta en el cuadro — la causa de que
    manos "parecidas" en una zona similar de pantalla disparasen falsos
    positivos.

    coords: array (21, 3). Si la mano no fue detectada (todo ceros), se
    retorna sin cambios.
    """
    if not np.any(coords):
        return coords
    coords = coords - coords[_MUNECA_IDX]
    escala = np.linalg.norm(coords[_MCP_MEDIO_IDX])
    if escala > 1e-6:
        coords = coords / escala
    return coords


# ─── Extracción de landmarks ──────────────────────────────────────────────────

def extraer_landmarks(res_hands, res_face) -> np.ndarray:
    """
    Concatena cara + mano_izq + mano_der → vector (1530,).

    Bloque de cara: 1404 slots en total.
      - Posiciones [0 : 333] → 111 landmarks discriminativos, normalizados
        (centrados en nariz, escalados por distancia interpupilar).
      - Posiciones [333:1404] → ceros (sin usar).
    Bloque de manos: cada mano normalizada con normalizar_mano() — centrada en
    su muñeca y escalada por su tamaño, igual que el bloque de cara.

    Para señas de modalidad 'manos', aplicar_mascara zeroa todo [0:1404],
    por lo que el cambio del bloque de cara es transparente para ese pipeline.
    """
    cara = np.zeros(FACE_LANDMARKS, dtype=np.float32)

    if res_face.multi_face_landmarks:
        lm_all = res_face.multi_face_landmarks[0].landmark
        coords = np.array(
            [[lm_all[i].x, lm_all[i].y, lm_all[i].z] for i in FACE_KEY_INDICES],
            dtype=np.float32,
        )  # (111, 3)

        # Centrar en punta de nariz, escalar por distancia interpupilar
        nariz = coords[_NARIZ_POS]
        coords = coords - nariz
        dist_ip = np.linalg.norm(coords[_OJO_DER_POS] - coords[_OJO_IZQ_POS])
        if dist_ip > 1e-6:
            coords = coords / dist_ip

        cara[:_FACE_KEY_FEATURES] = coords.flatten()   # 333 valores; [333:1404] queda en 0

    mano_izq = np.zeros(HAND_LANDMARKS, dtype=np.float32)
    mano_der = np.zeros(HAND_LANDMARKS, dtype=np.float32)

    if res_hands.multi_hand_landmarks and res_hands.multi_handedness:
        for hand_lm, handedness in zip(
            res_hands.multi_hand_landmarks,
            res_hands.multi_handedness,
        ):
            coords_m = np.array(
                [[p.x, p.y, p.z] for p in hand_lm.landmark],
                dtype=np.float32,
            )
            coords_m = normalizar_mano(coords_m).flatten()
            if handedness.classification[0].label == "Left":
                mano_izq = coords_m
            else:
                mano_der = coords_m

    return np.concatenate([cara, mano_izq, mano_der])


# ─── Hard Masking ─────────────────────────────────────────────────────────────

def aplicar_mascara(frame: np.ndarray, modalidad: str) -> np.ndarray:
    """
    Zeroa los canales que no corresponden a la modalidad de la seña.
    Funciona con shape (1530,) y (N, 1530).
    """
    frame = frame.copy()
    if modalidad == "manos":
        frame[..., :FACE_END] = 0.0
    elif modalidad == "rostro":
        frame[..., FACE_END:] = 0.0
    return frame


# ─── Feature Weighting ────────────────────────────────────────────────────────

def aplicar_weighting(seq: np.ndarray, modalidad: str,
                      hand_weight: float = 5.0) -> np.ndarray:
    """
    Amplifica los índices de mano para compensar el desbalance cara/manos
    en modalidad 'ambos' (cara=91.8% vs manos=8.2% del vector).

    Con hand_weight=5: manos pasan de 8.2% a ~31% de influencia efectiva.
    Funciona con shape (1530,) y (N, 1530).
    Solo tiene efecto cuando modalidad == 'ambos'.
    """
    if modalidad == "ambos" and hand_weight != 1.0:
        seq = seq.copy()
        seq[..., FACE_END:] *= hand_weight
    return seq


# ─── Ruta jerárquica del dataset ──────────────────────────────────────────────

def ruta_sena(dataset_dir: str, tipo: str, modalidad: str, nombre: str) -> str:
    """
    Devuelve la ruta absoluta a la carpeta de una seña dentro del dataset
    jerárquico: dataset_dir/{tipo}/{modalidad}/{nombre}/
    """
    import os
    return os.path.join(dataset_dir, tipo, modalidad, nombre)
