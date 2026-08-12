// JavaScript port of geometria_avanzada.py (HandModel approach).
// Per hand: 441D HandModel (all pairwise angles between 21 connections) +
// 3D wrist trajectory scaled by sqrt(441/3) for equal DTW influence.
// Total: 444D per hand, 888D for two hands.

// MediaPipe HAND_CONNECTIONS in fixed order — must match geometria_avanzada.py.
const HAND_CONNECTIONS_MODEL = [
  [0, 1], [1, 2], [2, 3], [3, 4],         // Thumb
  [0, 5], [5, 6], [6, 7], [7, 8],         // Index
  [5, 9], [9, 10], [10, 11], [11, 12],    // Middle
  [9, 13], [13, 14], [14, 15], [15, 16],  // Ring
  [13, 17], [17, 18], [18, 19], [19, 20], // Pinky
  [0, 17],                                  // Palm bridge
];

const N_CONNECTIONS = HAND_CONNECTIONS_MODEL.length;  // 21
const MUNECA_IDX = 0;

const N_EMBEDDING = N_CONNECTIONS * N_CONNECTIONS;    // 441
const N_TRAYECTORIA = 3;
const N_FEATURES_MANO = N_EMBEDDING + N_TRAYECTORIA;  // 444
export const N_FEATURES_DINAMICAS = N_FEATURES_MANO * 2;  // 888

// Scales trajectory so it has equal DTW influence as the 441D hand shape.
// Matches geometria_avanzada.py _TRAJ_SCALE = sqrt(441 / 3).
const TRAJ_SCALE = Math.sqrt(N_EMBEDDING / N_TRAYECTORIA);  // ~12.12

// Trajectory offset within each hand block (index 441 for LH, 885 for RH).
const TRAYECTORIA_INICIO = N_EMBEDDING;                    // 441
const TRAYECTORIA_RH_INICIO = N_FEATURES_MANO + N_EMBEDDING; // 885

function handModelEmbedding(landmarks) {
  // 21 connection vectors
  const connections = HAND_CONNECTIONS_MODEL.map(([a, b]) => [
    landmarks[b].x - landmarks[a].x,
    landmarks[b].y - landmarks[a].y,
    landmarks[b].z - landmarks[a].z,
  ]);

  // Unit-normalize (zero vector stays zero)
  const norms = connections.map(([x, y, z]) => Math.sqrt(x * x + y * y + z * z));
  const normed = connections.map(([x, y, z], i) => {
    const n = norms[i];
    return n > 1e-10 ? [x / n, y / n, z / n] : [0, 0, 0];
  });

  // All 21x21 pairwise angles
  const angles = new Float64Array(N_EMBEDDING);
  for (let i = 0; i < N_CONNECTIONS; i++) {
    for (let j = 0; j < N_CONNECTIONS; j++) {
      if (norms[i] < 1e-10 || norms[j] < 1e-10) {
        angles[i * N_CONNECTIONS + j] = 0;
        continue;
      }
      const [ax, ay, az] = normed[i];
      const [bx, by, bz] = normed[j];
      const dot = Math.max(-1, Math.min(1, ax * bx + ay * by + az * bz));
      angles[i * N_CONNECTIONS + j] = Math.acos(dot);
    }
  }
  return angles;
}

/**
 * Returns a Float64Array of 888 values per frame: for each hand (left, right)
 * — 441 HandModel angles + 3 wrist trajectory (absolute position, scaled).
 * Block is zeros if the hand was not detected.
 *
 * Same mirroring convention as before: HandLandmarker reports "Left" for the
 * user's right hand when the frame arrives mirrored.
 */
export function extraerFeaturesDinamicas(resultadosManos) {
  const salida = new Float64Array(N_FEATURES_DINAMICAS);

  const manos = resultadosManos?.landmarks;
  const lateralidades = resultadosManos?.handednesses;
  if (manos && lateralidades) {
    for (let i = 0; i < manos.length; i++) {
      const etiqueta = lateralidades[i]?.[0]?.categoryName;
      const landmarks = manos[i];

      const embedding = handModelEmbedding(landmarks);
      const muneca = landmarks[MUNECA_IDX];

      // "Left" label -> right hand of user (index 1 block); "Right" -> index 0
      const base = (etiqueta === "Left" ? 1 : 0) * N_FEATURES_MANO;

      for (let j = 0; j < N_EMBEDDING; j++) salida[base + j] = embedding[j];
      salida[base + TRAYECTORIA_INICIO] = muneca.x * TRAJ_SCALE;
      salida[base + TRAYECTORIA_INICIO + 1] = muneca.y * TRAJ_SCALE;
      salida[base + TRAYECTORIA_INICIO + 2] = muneca.z * TRAJ_SCALE;
    }
  }

  return salida;
}

/**
 * Converts wrist trajectory columns of a 30-frame buffer (array of
 * Float64Array(888)) from absolute position to delta vs. frame 0.
 * HandModel embedding is left unchanged.
 * Must be applied identically to the template (already done during export)
 * and to the live attempt before DTW comparison.
 */
export function normalizarSecuenciaDinamica(buffer) {
  const salida = buffer.map((frame) => Float64Array.from(frame));
  for (const inicio of [TRAYECTORIA_INICIO, TRAYECTORIA_RH_INICIO]) {
    const ox = salida[0][inicio];
    const oy = salida[0][inicio + 1];
    const oz = salida[0][inicio + 2];
    for (let f = 0; f < salida.length; f++) {
      salida[f][inicio] -= ox;
      salida[f][inicio + 1] -= oy;
      salida[f][inicio + 2] -= oz;
    }
  }
  return salida;
}
