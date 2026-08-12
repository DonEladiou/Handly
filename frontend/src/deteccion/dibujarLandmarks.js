// Conexiones estándar de MediaPipe para 21 puntos de mano
const CONEXIONES_MANO = [
  [0, 1], [1, 2], [2, 3], [3, 4],          // pulgar
  [0, 5], [5, 6], [6, 7], [7, 8],          // índice
  [5, 9], [9, 10], [10, 11], [11, 12],     // medio
  [9, 13], [13, 14], [14, 15], [15, 16],   // anular
  [13, 17], [17, 18], [18, 19], [19, 20],  // meñique
  [0, 17],                                  // palma exterior
];

// Puntas de dedos y muñeca — se dibujan más grandes
const PUNTAS_MANO = new Set([0, 4, 8, 12, 16, 20]);

// Conexiones de rostro: solo cejas, ojos, nariz, boca y pómulos
const CONEXIONES_OJO_DERECHO = [
  [33, 7], [7, 163], [163, 144], [144, 145], [145, 153], [153, 154],
  [154, 155], [155, 133], [133, 173], [173, 157], [157, 158], [158, 159],
  [159, 160], [160, 161], [161, 246], [246, 33],
];

const CONEXIONES_OJO_IZQUIERDO = [
  [263, 249], [249, 390], [390, 373], [373, 374], [374, 380], [380, 381],
  [381, 382], [382, 362], [362, 398], [398, 384], [384, 385], [385, 386],
  [386, 387], [387, 388], [388, 466], [466, 263],
];

const CONEXIONES_CEJA_DERECHA = [
  [46, 53], [53, 52], [52, 65], [65, 55],
  [70, 63], [63, 105], [105, 66], [66, 107],
];

const CONEXIONES_CEJA_IZQUIERDA = [
  [276, 283], [283, 282], [282, 295], [295, 285],
  [300, 293], [293, 334], [334, 296], [296, 336],
];

const CONEXIONES_BOCA = [
  // labio exterior
  [61, 185], [185, 40], [40, 39], [39, 37], [37, 0], [0, 267],
  [267, 269], [269, 270], [270, 409], [409, 291], [291, 375],
  [375, 321], [321, 405], [405, 314], [314, 17], [17, 84],
  [84, 181], [181, 91], [91, 146], [146, 61],
  // labio interior
  [78, 191], [191, 80], [80, 81], [81, 82], [82, 13], [13, 312],
  [312, 311], [311, 310], [310, 415], [415, 308], [308, 324],
  [324, 318], [318, 402], [402, 317], [317, 14], [14, 87],
  [87, 178], [178, 88], [88, 95], [95, 78],
];

const CONEXIONES_NARIZ = [
  // puente nasal
  [168, 6], [6, 197], [197, 195], [195, 5], [5, 4],
  // punta y base
  [4, 1], [1, 19], [19, 94], [94, 2],
  // ventanas nasales
  [2, 98], [98, 97], [2, 326], [326, 327],
];

const CONEXIONES_POMULOS = [
  // pómulo derecho (desde perspectiva frontal)
  [234, 127], [127, 116], [116, 117], [117, 118], [118, 119], [119, 120],
  [120, 121], [121, 128],
  // pómulo izquierdo
  [454, 356], [356, 345], [345, 346], [346, 347], [347, 348], [348, 349],
  [349, 350], [350, 357],
];

const TODAS_CONEXIONES_ROSTRO = [
  ...CONEXIONES_OJO_DERECHO,
  ...CONEXIONES_OJO_IZQUIERDO,
  ...CONEXIONES_CEJA_DERECHA,
  ...CONEXIONES_CEJA_IZQUIERDA,
  ...CONEXIONES_BOCA,
  ...CONEXIONES_NARIZ,
  ...CONEXIONES_POMULOS,
];

// Pre-calcular índices únicos usados en rostro para dibujar los puntos
const INDICES_ROSTRO = new Set(TODAS_CONEXIONES_ROSTRO.flat());

/**
 * toX / toY son funciones que convierten coordenadas normalizadas [0,1]
 * (espacio de MediaPipe) a píxeles CSS del canvas, aplicando el transform
 * de objectFit:cover que calcula CuadroCamara.
 */
export function dibujarManos(ctx, landmarksManos, toX, toY) {
  if (!landmarksManos?.length) return;

  for (const mano of landmarksManos) {
    ctx.save();
    ctx.lineWidth = 2;
    ctx.strokeStyle = "rgba(0, 255, 120, 0.85)";

    for (const [a, b] of CONEXIONES_MANO) {
      const la = mano[a];
      const lb = mano[b];
      if (!la || !lb) continue;
      ctx.beginPath();
      ctx.moveTo(toX(la.x), toY(la.y));
      ctx.lineTo(toX(lb.x), toY(lb.y));
      ctx.stroke();
    }

    for (let i = 0; i < mano.length; i++) {
      const lm = mano[i];
      if (!lm) continue;
      const radio = PUNTAS_MANO.has(i) ? 5 : 3;
      ctx.fillStyle = PUNTAS_MANO.has(i)
        ? "rgba(255, 255, 255, 0.95)"
        : "rgba(0, 255, 120, 0.9)";
      ctx.beginPath();
      ctx.arc(toX(lm.x), toY(lm.y), radio, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }
}

export function dibujarRostro(ctx, landmarksRostro, toX, toY) {
  if (!landmarksRostro?.length) return;
  const cara = landmarksRostro[0];
  if (!cara) return;

  ctx.save();
  ctx.lineWidth = 1.5;
  ctx.strokeStyle = "rgba(0, 200, 255, 0.8)";

  for (const [a, b] of TODAS_CONEXIONES_ROSTRO) {
    const la = cara[a];
    const lb = cara[b];
    if (!la || !lb) continue;
    ctx.beginPath();
    ctx.moveTo(toX(la.x), toY(la.y));
    ctx.lineTo(toX(lb.x), toY(lb.y));
    ctx.stroke();
  }

  ctx.fillStyle = "rgba(0, 220, 255, 0.9)";
  for (const i of INDICES_ROSTRO) {
    const lm = cara[i];
    if (!lm) continue;
    ctx.beginPath();
    ctx.arc(toX(lm.x), toY(lm.y), 2, 0, Math.PI * 2);
    ctx.fill();
  }

  ctx.restore();
}
