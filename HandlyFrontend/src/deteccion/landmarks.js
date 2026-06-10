import {
  FilesetResolver,
  HandLandmarker,
  FaceLandmarker,
} from "@mediapipe/tasks-vision";

const WASM_URL =
  "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.35/wasm";

const CONFIDENCE = 0.7;

let handLandmarker = null;
let faceLandmarker = null;
let inicializando = null;

// Lienzo oculto compartido para espejar el frame antes de detectar — replica
// el `cv2.flip(frame, 1)` que el pipeline de escritorio aplica ANTES de pasar
// el frame a MediaPipe. Sin esto, la lateralidad de manos ("Left"/"Right") y
// las coordenadas x quedarían invertidas respecto al modelo entrenado.
let lienzo = null;
let lienzoCtx = null;

function espejarFrame(video) {
  const w = video.videoWidth;
  const h = video.videoHeight;
  if (!w || !h) return null;

  if (!lienzo) {
    lienzo = document.createElement("canvas");
    lienzoCtx = lienzo.getContext("2d", { willReadFrequently: true });
  }
  if (lienzo.width !== w || lienzo.height !== h) {
    lienzo.width = w;
    lienzo.height = h;
  }

  lienzoCtx.save();
  lienzoCtx.translate(w, 0);
  lienzoCtx.scale(-1, 1);
  lienzoCtx.drawImage(video, 0, 0, w, h);
  lienzoCtx.restore();
  return lienzo;
}

/**
 * Crea (una sola vez, compartido entre motores) el HandLandmarker y el
 * FaceLandmarker de MediaPipe Tasks Vision, con las mismas confidencias que
 * usa el pipeline de escritorio (min_detection/tracking_confidence = 0.7).
 */
export async function iniciarLandmarker() {
  if (handLandmarker && faceLandmarker) return { handLandmarker, faceLandmarker };
  if (inicializando) return inicializando;

  inicializando = (async () => {
    const fileset = await FilesetResolver.forVisionTasks(WASM_URL);

    handLandmarker = await HandLandmarker.createFromOptions(fileset, {
      baseOptions: {
        modelAssetPath:
          "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
      },
      runningMode: "VIDEO",
      numHands: 2,
      minHandDetectionConfidence: CONFIDENCE,
      minHandPresenceConfidence: CONFIDENCE,
      minTrackingConfidence: CONFIDENCE,
    });

    faceLandmarker = await FaceLandmarker.createFromOptions(fileset, {
      baseOptions: {
        modelAssetPath:
          "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
      },
      runningMode: "VIDEO",
      numFaces: 1,
      minFaceDetectionConfidence: CONFIDENCE,
      minFacePresenceConfidence: CONFIDENCE,
      minTrackingConfidence: CONFIDENCE,
    });

    return { handLandmarker, faceLandmarker };
  })();

  return inicializando;
}

export function detenerLandmarker() {
  handLandmarker?.close();
  faceLandmarker?.close();
  handLandmarker = null;
  faceLandmarker = null;
  inicializando = null;
}

/**
 * Detecta manos y rostro en el frame de video actual. `t` es el timestamp en
 * milisegundos de `performance.now()` (debe ser estrictamente creciente entre
 * llamadas, como exige `detectForVideo`).
 */
export function detectarFrame(video, t) {
  const fuente = espejarFrame(video) ?? video;
  const resultadosManos = handLandmarker?.detectForVideo(fuente, t) ?? null;
  const resultadosRostro = faceLandmarker?.detectForVideo(fuente, t) ?? null;
  return { resultadosManos, resultadosRostro };
}
