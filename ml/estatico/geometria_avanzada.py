import numpy as np
from scipy.spatial.distance import euclidean

# MediaPipe HAND_CONNECTIONS (21 connections) in a fixed order so Python and
# JavaScript produce identical 441-element embeddings.
_HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),         # Thumb
    (0, 5), (5, 6), (6, 7), (7, 8),         # Index
    (5, 9), (9, 10), (10, 11), (11, 12),    # Middle
    (9, 13), (13, 14), (14, 15), (15, 16),  # Ring
    (13, 17), (17, 18), (18, 19), (19, 20), # Pinky
    (0, 17),                                  # Palm bridge
]

_N_CONNECTIONS = len(_HAND_CONNECTIONS)   # 21
_MUNECA_IDX    = 0

# Feature layout per hand: [HandModel embedding (441), wrist trajectory (3)] = 444
# Two hands -> 888 total.
N_EMBEDDING          = _N_CONNECTIONS * _N_CONNECTIONS  # 441
N_TRAYECTORIA        = 3
N_FEATURES_MANO      = N_EMBEDDING + N_TRAYECTORIA      # 444
N_FEATURES_DINAMICAS = N_FEATURES_MANO * 2              # 888

_TRAYECTORIA_INICIO = N_EMBEDDING  # 441 — offset within each hand block

# Scale trajectory so it has equal DTW influence as the 441D hand shape.
# Matches Sign-Language-Recognition's separate normalized DTW approach:
# shape normalized by sqrt(441), trajectory by sqrt(3) -> ratio = sqrt(441/3).
_TRAJ_SCALE = float(np.sqrt(N_EMBEDDING / N_TRAYECTORIA))  # ~12.12


def _hand_model_embedding(puntos: np.ndarray) -> np.ndarray:
    """
    441D HandModel: angles between all 21x21 pairs of hand connections.
    Port of HandModel from Sign-Language-Recognition--MediaPipe-DTW.
    puntos: (21, 3)  ->  returns (441,) in radians.
    """
    connections = np.array(
        [puntos[b] - puntos[a] for a, b in _HAND_CONNECTIONS], dtype=np.float32
    )  # (21, 3)

    norms = np.linalg.norm(connections, axis=1)   # (21,)
    valid = norms > 1e-10
    connections_norm = np.zeros_like(connections)
    connections_norm[valid] = connections[valid] / norms[valid, np.newaxis]

    dots   = np.clip(connections_norm @ connections_norm.T, -1.0, 1.0)
    angles = np.arccos(dots)

    # Zero-length connections have undefined angle; set to 0
    invalid = ~valid
    angles[invalid, :] = 0.0
    angles[:, invalid] = 0.0

    return angles.flatten()  # (441,)


def extraer_features_dinamicas(results) -> np.ndarray:
    """
    Devuelve un vector de 888 valores por frame (444 por mano):
    441 HandModel + 3 trayectoria de muneca escalada.
    Mano ausente -> bloque en ceros.
    """
    salida = np.zeros((2, N_FEATURES_MANO), dtype=np.float32)

    if results.multi_hand_landmarks:
        for hand_idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
            label  = results.multi_handedness[hand_idx].classification[0].label
            puntos = np.array([[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark])

            bloque = np.zeros(N_FEATURES_MANO, dtype=np.float32)
            bloque[:N_EMBEDDING] = _hand_model_embedding(puntos)
            bloque[_TRAYECTORIA_INICIO:_TRAYECTORIA_INICIO + N_TRAYECTORIA] = (
                puntos[_MUNECA_IDX] * _TRAJ_SCALE
            )

            salida[0 if label == 'Left' else 1] = bloque

    return salida.flatten()


def normalizar_secuencia_dinamica(secuencia: np.ndarray) -> np.ndarray:
    """
    Convierte las columnas de trayectoria de una secuencia (N, 888) a delta
    respecto al primer frame. HandModel embedding queda intacto.
    Debe aplicarse identicamente a la plantilla y al intento en vivo.
    """
    secuencia = secuencia.copy()
    for inicio in (_TRAYECTORIA_INICIO,
                   _TRAYECTORIA_INICIO + N_FEATURES_MANO):  # LH: 441, RH: 885
        fin = inicio + N_TRAYECTORIA
        secuencia[:, inicio:fin] -= secuencia[0, inicio:fin]
    return secuencia


def calcular_dtw(seq1, seq2):
    """Distancia DTW normalizada por longitud entre dos secuencias."""
    n, m = len(seq1), len(seq2)
    dtw_matrix = np.full((n + 1, m + 1), np.inf)
    dtw_matrix[0, 0] = 0

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            costo = euclidean(seq1[i-1], seq2[j-1])
            dtw_matrix[i, j] = costo + min(
                dtw_matrix[i-1, j],
                dtw_matrix[i, j-1],
                dtw_matrix[i-1, j-1]
            )

    return dtw_matrix[n, m] / n
