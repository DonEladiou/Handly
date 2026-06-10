// Puerto 1:1 de handly_utils.py — mismas constantes, mismo orden de
// operaciones y mismas normalizaciones que el pipeline de escritorio, para
// que el vector de 1530 features sea idéntico al que ve el modelo en Python.

// ─── Indices de landmarks faciales discriminativos (111 de 468) ──────────────
export const FACE_KEY_INDICES = [
  // Ceja izquierda (10 pts)
  70, 63, 105, 66, 107, 55, 65, 52, 53, 46,
  // Ceja derecha (10 pts)
  300, 293, 334, 296, 336, 285, 295, 282, 283, 276,
  // Ojo izquierdo (16 pts)
  33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246,
  // Ojo derecho (16 pts)
  362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398,
  // Labios exteriores (20 pts)
  61, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185, 91, 146, 76,
  // Labios interiores (20 pts)
  78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191,
  // Nariz (11 pts)
  1, 2, 98, 327, 168, 197, 195, 5, 4, 48, 278,
  // Mejillas (8 pts)
  116, 123, 147, 213, 345, 352, 376, 433,
];

const _FACE_KEY_FEATURES = FACE_KEY_INDICES.length * 3; // 333
const _NARIZ_POS = FACE_KEY_INDICES.indexOf(1);
const _OJO_IZQ_POS = FACE_KEY_INDICES.indexOf(33);
const _OJO_DER_POS = FACE_KEY_INDICES.indexOf(263);

export const FACE_LANDMARKS = 468 * 3; // 1404
export const HAND_LANDMARKS = 21 * 3; // 63
export const FEATURE_SIZE = 1530;
export const FACE_END = FACE_LANDMARKS;
export const SEQUENCE_LENGTH = 30;

const _MUNECA_IDX = 0;
const _MCP_MEDIO_IDX = 9;

/**
 * Centra los 21 landmarks de una mano en la muñeca y escala por la distancia
 * muñeca→nudillo medio. `coords` es un Float32Array (63,) en orden [x,y,z]×21.
 * Si la mano no fue detectada (todo ceros) se retorna sin cambios.
 */
export function normalizarMano(coords) {
  let todoCero = true;
  for (let i = 0; i < coords.length; i++) {
    if (coords[i] !== 0) {
      todoCero = false;
      break;
    }
  }
  if (todoCero) return coords;

  const ox = coords[_MUNECA_IDX * 3];
  const oy = coords[_MUNECA_IDX * 3 + 1];
  const oz = coords[_MUNECA_IDX * 3 + 2];

  const centrado = new Float32Array(coords.length);
  for (let i = 0; i < 21; i++) {
    centrado[i * 3] = coords[i * 3] - ox;
    centrado[i * 3 + 1] = coords[i * 3 + 1] - oy;
    centrado[i * 3 + 2] = coords[i * 3 + 2] - oz;
  }

  const mx = centrado[_MCP_MEDIO_IDX * 3];
  const my = centrado[_MCP_MEDIO_IDX * 3 + 1];
  const mz = centrado[_MCP_MEDIO_IDX * 3 + 2];
  const escala = Math.sqrt(mx * mx + my * my + mz * mz);

  if (escala > 1e-6) {
    for (let i = 0; i < centrado.length; i++) centrado[i] /= escala;
  }
  return centrado;
}

function manoAFloat32(landmarks) {
  const coords = new Float32Array(HAND_LANDMARKS);
  for (let i = 0; i < 21; i++) {
    const p = landmarks[i];
    coords[i * 3] = p.x;
    coords[i * 3 + 1] = p.y;
    coords[i * 3 + 2] = p.z;
  }
  return coords;
}

/**
 * Concatena cara + mano_izq + mano_der → Float32Array (1530,), replicando
 * extraer_landmarks de handly_utils.py. `resultadosManos`/`resultadosRostro`
 * son los HandLandmarkerResult/FaceLandmarkerResult de @mediapipe/tasks-vision.
 */
export function extraerLandmarks(resultadosManos, resultadosRostro) {
  const cara = new Float32Array(FACE_LANDMARKS);

  const carasDetectadas = resultadosRostro?.faceLandmarks;
  if (carasDetectadas && carasDetectadas.length > 0) {
    const lm = carasDetectadas[0];
    const coords = new Float32Array(_FACE_KEY_FEATURES);
    for (let i = 0; i < FACE_KEY_INDICES.length; i++) {
      const p = lm[FACE_KEY_INDICES[i]];
      coords[i * 3] = p.x;
      coords[i * 3 + 1] = p.y;
      coords[i * 3 + 2] = p.z;
    }

    const nx = coords[_NARIZ_POS * 3];
    const ny = coords[_NARIZ_POS * 3 + 1];
    const nz = coords[_NARIZ_POS * 3 + 2];
    for (let i = 0; i < FACE_KEY_INDICES.length; i++) {
      coords[i * 3] -= nx;
      coords[i * 3 + 1] -= ny;
      coords[i * 3 + 2] -= nz;
    }

    const dx = coords[_OJO_DER_POS * 3] - coords[_OJO_IZQ_POS * 3];
    const dy = coords[_OJO_DER_POS * 3 + 1] - coords[_OJO_IZQ_POS * 3 + 1];
    const dz = coords[_OJO_DER_POS * 3 + 2] - coords[_OJO_IZQ_POS * 3 + 2];
    const distIp = Math.sqrt(dx * dx + dy * dy + dz * dz);
    if (distIp > 1e-6) {
      for (let i = 0; i < coords.length; i++) coords[i] /= distIp;
    }

    cara.set(coords, 0); // [333:1404] queda en 0
  }

  let manoIzq = new Float32Array(HAND_LANDMARKS);
  let manoDer = new Float32Array(HAND_LANDMARKS);

  const manosDetectadas = resultadosManos?.landmarks;
  const lateralidades = resultadosManos?.handednesses;
  if (manosDetectadas && lateralidades) {
    for (let i = 0; i < manosDetectadas.length; i++) {
      const coordsM = normalizarMano(manoAFloat32(manosDetectadas[i]));
      const etiqueta = lateralidades[i]?.[0]?.categoryName;
      // OJO: esto NO es un error — es una corrección necesaria. A diferencia de
      // `mp.solutions.hands` (legado, usado en testear_modelo.py), el
      // HandLandmarker de Tasks Vision reporta la lateralidad de forma opuesta
      // a la mano real cuando recibe el frame espejado: a la mano DERECHA real
      // del usuario la etiqueta como "Left" (y viceversa). Por eso el
      // `categoryName` que aparece en los logs de depuración parece "al revés"
      // — es justamente lo que se espera, y se invierte aquí para que el dato
      // caiga en el mismo slot (mano_izq/mano_der) que produce el pipeline de
      // escritorio para el mismo gesto físico (verificado con logging: mano
      // derecha real -> categoryName "Left").
      if (etiqueta === "Left") {
        manoDer = coordsM;
      } else {
        manoIzq = coordsM;
      }
    }
  }

  const salida = new Float32Array(FEATURE_SIZE);
  salida.set(cara, 0);
  salida.set(manoIzq, FACE_LANDMARKS);
  salida.set(manoDer, FACE_LANDMARKS + HAND_LANDMARKS);
  return salida;
}

/** Zeroa los canales que no corresponden a la modalidad de la seña. */
export function aplicarMascara(vector, modalidad) {
  const salida = vector.slice();
  if (modalidad === "manos") {
    salida.fill(0, 0, FACE_END);
  } else if (modalidad === "rostro") {
    salida.fill(0, FACE_END);
  }
  return salida;
}

/** Amplifica los índices de mano para compensar el desbalance cara/manos en modalidad "ambos". */
export function aplicarWeighting(vector, modalidad, handWeight = 5.0) {
  if (modalidad === "ambos" && handWeight !== 1.0) {
    const salida = vector.slice();
    for (let i = FACE_END; i < salida.length; i++) salida[i] *= handWeight;
    return salida;
  }
  return vector;
}
