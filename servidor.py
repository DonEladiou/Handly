import base64
import os
import pickle
import sys

import cv2
import mediapipe
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from sign_recorder import SignRecorder
from utils.mediapipe_utils import mediapipe_detection

CACHE_PATH = os.path.join("data", "cache.pkl")
FRONTEND_DIST = os.path.join("HandlyFrontend", "dist")

if not os.path.exists(CACHE_PATH):
    print(f"No se encontró '{CACHE_PATH}'. Corre primero: python preparar_dataset.py")
    sys.exit(1)

if not os.path.exists(FRONTEND_DIST):
    print(
        f"No se encontró '{FRONTEND_DIST}'. Corre primero: "
        f"cd HandlyFrontend && npm install && npm run build"
    )
    sys.exit(1)

with open(CACHE_PATH, "rb") as f:
    cache = pickle.load(f)

reference_signs   = cache["reference_signs"]
reference_baselines = cache["reference_baselines"]

app = FastAPI()


@app.get("/signos")
async def get_signs():
    return {"signos": sorted(reference_signs["name"].unique().tolist())}


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()

    # Una copia propia del DataFrame de referencia por conexión, para que
    # SignRecorder pueda escribir la columna "distance" sin pisar a otros
    # clientes conectados al mismo tiempo.
    sign_recorder = SignRecorder(reference_signs.copy(), reference_baselines=reference_baselines)
    current_sign = ""

    with mediapipe.solutions.holistic.Holistic(
        min_detection_confidence=0.5, min_tracking_confidence=0.5
    ) as holistic:
        try:
            while True:
                data       = await ws.receive_json()
                sign_name  = data.get("sign", "")
                frame_b64  = data.get("frame", "")
                start      = bool(data.get("start", False))

                if not sign_name or not frame_b64:
                    continue

                if sign_name != current_sign:
                    current_sign = sign_name
                    sign_recorder.is_recording = False
                    sign_recorder.recorded_results = []
                    sign_recorder.last_scores = {}

                if "," in frame_b64:
                    frame_b64 = frame_b64.split(",", 1)[1]

                arr   = np.frombuffer(base64.b64decode(frame_b64), np.uint8)
                frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                if frame is None:
                    continue

                _, results = mediapipe_detection(frame, holistic)

                # "start" llega en el primer frame tras la cuenta regresiva del
                # frontend: equivale a presionar 'r' en practicar.py.
                if start and not sign_recorder.is_recording:
                    sign_recorder.record()

                if sign_recorder.is_recording:
                    sign_recorder.process_results(results)

                progress = (
                    round(100 * len(sign_recorder.recorded_results) / sign_recorder.seq_len)
                    if sign_recorder.is_recording
                    else 0
                )
                score = sign_recorder.last_scores.get(sign_name)

                await ws.send_json({
                    "score":     score,
                    "recording": sign_recorder.is_recording,
                    "progress":  progress,
                    "message":   sign_recorder.last_result,
                })

        except WebSocketDisconnect:
            pass


# Build de HandlyFrontend (HashRouter, así que toda la navegación ocurre en el
# fragmento "#" y el servidor solo necesita servir los archivos estáticos).
app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("servidor:app", host="127.0.0.1", port=8000, reload=False)
