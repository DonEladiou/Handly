import os
import pickle
import sys

import cv2
import mediapipe

from utils.mediapipe_utils import mediapipe_detection
from sign_recorder import SignRecorder
from webcam_manager import WebcamManager

CACHE_PATH = os.path.join("data", "cache.pkl")


if __name__ == "__main__":
    if not os.path.exists(CACHE_PATH):
        print(f"No se encontró '{CACHE_PATH}'.")
        print("Corre primero: python preparar_dataset.py")
        sys.exit(1)

    print("Cargando dataset...")
    with open(CACHE_PATH, "rb") as f:
        cache = pickle.load(f)

    sign_recorder = SignRecorder(
        cache["reference_signs"],
        reference_baselines=cache["reference_baselines"],
    )
    webcam_manager = WebcamManager()

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    with mediapipe.solutions.holistic.Holistic(
        min_detection_confidence=0.5, min_tracking_confidence=0.5
    ) as holistic:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            image, results = mediapipe_detection(frame, holistic)
            sign_detected, is_recording = sign_recorder.process_results(results)
            webcam_manager.update(frame, results, sign_detected, is_recording, sign_recorder.last_scores)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("r"):
                sign_recorder.record()
            elif key == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()
