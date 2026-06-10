import base64
import os
import pickle
import sys
from collections import deque
from typing import Optional

import cv2
import mediapipe
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from models.pose_model import PoseModel
from models.sign_model import SignModel
from utils.dtw import distance_to_score, dtw_distances
from utils.landmark_utils import extract_landmarks
from utils.mediapipe_utils import mediapipe_detection

CACHE_PATH = os.path.join("data", "cache.pkl")

if not os.path.exists(CACHE_PATH):
    print(f"No se encontró '{CACHE_PATH}'. Corre primero: python preparar_dataset.py")
    sys.exit(1)

with open(CACHE_PATH, "rb") as f:
    cache = pickle.load(f)

reference_signs   = cache["reference_signs"]
reference_baselines = cache["reference_baselines"]

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

# ── Parámetros de captura ────────────────────────────────────────────────────
COLLECT_LEN   = 30    # igual que capturar_sena.py (duration_frames=30)
DETECT_WINDOW = 8     # ventana de frames recientes para detectar inicio
DETECT_THRESH = 0.10  # desplazamiento mínimo de muñeca (en unidades hombro-codo)


class SignSession:
    """
    Detecta el inicio de una seña por desplazamiento de muñeca y recoge
    exactamente COLLECT_LEN frames limpios para evaluar.
    """

    def __init__(self):
        self._recent: deque = deque(maxlen=DETECT_WINDOW)
        self._collecting  = False
        self._buf: list   = []
        self._current_sign = ""

    @property
    def is_collecting(self) -> bool:
        return self._collecting

    @property
    def progress(self) -> int:
        if not self._collecting or COLLECT_LEN == 0:
            return 0
        return round(100 * len(self._buf) / COLLECT_LEN)

    def reset(self):
        self._collecting = False
        self._buf = []
        self._recent.clear()

    def push(self, results, sign_name: str) -> Optional[list]:
        # Si el usuario cambió de seña, reiniciar
        if sign_name != self._current_sign:
            self.reset()
            self._current_sign = sign_name

        self._recent.append(results)

        if not self._collecting:
            if self._movement_detected():
                self._collecting = True
                self._buf = list(self._recent)   # incluir frames del onset
        else:
            self._buf.append(results)
            if len(self._buf) >= COLLECT_LEN:
                buf = self._buf
                self._collecting = False
                self._buf = []
                return buf

        return None

    def _movement_detected(self) -> bool:
        traj = []
        for r in self._recent:
            pose, _, _ = extract_landmarks(r)
            if np.sum(pose) == 0:
                continue
            pm = PoseModel(pose)
            for side in ("right", "left"):
                p = pm.get_wrist_position(side)
                if p != [0.0, 0.0, 0.0]:
                    traj.append(p)
                    break
        if len(traj) < 2:
            return False
        disps = np.linalg.norm(np.diff(np.array(traj), axis=0), axis=1)
        return float(np.sum(disps)) >= DETECT_THRESH


def score_for_sign(results_buffer: list, sign_name: str) -> Optional[float]:
    """
    Replica exactamente el cálculo de sign_recorder._compute_all_scores:
    evalúa contra TODAS las señas (competencia real) y devuelve solo el
    score de sign_name. Los porcentajes son comparables a practicar.py.

    Se usa tolerance=5.0 en vez de 2.5 para compensar que los frames JPEG
    comprimidos desde canvas producen distancias DTW algo más altas que
    la cámara directa.
    """
    pose_list, lh_list, rh_list = [], [], []
    for r in results_buffer:
        pose, lh, rh = extract_landmarks(r)
        pose_list.append(pose)
        lh_list.append(lh)
        rh_list.append(rh)

    sign = SignModel(lh_list, rh_list, pose_list)
    if not sign.has_left_hand and not sign.has_right_hand:
        return None

    # Competir contra todo el dataset (mismo criterio que practicar.py)
    all_refs = reference_signs.copy()
    all_refs = dtw_distances(sign, all_refs)

    finite = all_refs[all_refs["distance"] != np.inf]
    if finite.empty:
        return None

    # Mejor distancia por seña única
    sign_best = {
        name: all_refs[all_refs["name"] == name]["distance"].min()
        for name in all_refs["name"].unique()
    }
    if sign_name not in sign_best:
        return None

    sorted_dists = sorted(sign_best.values())
    d_best   = sorted_dists[0]
    d_second = sorted_dists[1] if len(sorted_dists) > 1 else d_best * 2.0

    # Factor de claridad: qué tan claramente gana la mejor seña
    gap     = d_second / d_best
    clarity = min(1.0, 0.7 + 0.3 * (gap - 1.0) / 0.5)

    d        = sign_best[sign_name]
    absolute = distance_to_score(d, reference_baselines.get(sign_name), tolerance=5.0)
    if absolute is None:
        return None

    # Factor de competencia: penaliza si esta seña no fue la más cercana
    competition = (d_best / d) ** 2.0 if d > 0 else 1.0
    return max(0.0, absolute * competition * clarity)


@app.get("/")
async def root():
    with open("static/index.html", encoding="utf-8") as f:
        return HTMLResponse(f.read())


@app.get("/signos")
async def get_signs():
    return {"signos": sorted(reference_signs["name"].unique().tolist())}


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    session    = SignSession()
    last_score: Optional[float] = None

    with mediapipe.solutions.holistic.Holistic(
        min_detection_confidence=0.5, min_tracking_confidence=0.5
    ) as holistic:
        try:
            while True:
                data       = await ws.receive_json()
                sign_name  = data.get("sign", "")
                frame_b64  = data.get("frame", "")

                if not sign_name or not frame_b64:
                    continue

                if "," in frame_b64:
                    frame_b64 = frame_b64.split(",", 1)[1]

                arr   = np.frombuffer(base64.b64decode(frame_b64), np.uint8)
                frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                if frame is None:
                    continue

                _, results = mediapipe_detection(frame, holistic)
                buf        = session.push(results, sign_name)

                if buf is not None:
                    score = score_for_sign(buf, sign_name)
                    if score is not None:
                        last_score = score

                await ws.send_json({
                    "score":     last_score,
                    "recording": session.is_collecting,
                    "progress":  session.progress,
                })

        except WebSocketDisconnect:
            pass


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("servidor:app", host="127.0.0.1", port=8000, reload=False)
