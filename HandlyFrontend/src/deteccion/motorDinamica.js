import { extraerFeaturesDinamicas, normalizarSecuenciaDinamica } from "./geometriaAngulos";
import { calcularDtw } from "./dtw";
import { detectarFrame } from "./landmarks";
import { SEQUENCE_LENGTH } from "./features";

// Threshold for the sum-of-ranges movement gate, recalibrated for the 888D
// feature vector (was 2.0 with the old 42D vector).
// Tune with motor_tiempo_real.py if needed.
const UMBRAL_MOVIMIENTO_DTW = 30.0;

// Fallback max-distance when no calibrated baseline is available.
const UMBRAL_FALLBACK_DTW = 3.5;

function rangoDeMovimiento(buffer) {
  const dims = buffer[0].length;
  let suma = 0;
  for (let d = 0; d < dims; d++) {
    let min = Infinity;
    let max = -Infinity;
    for (let f = 0; f < buffer.length; f++) {
      const v = buffer[f][d];
      if (v < min) min = v;
      if (v > max) max = v;
    }
    suma += max - min;
  }
  return suma;
}

/**
 * Crea el motor de práctica para una seña dinámica de manos.
 *
 * Template JSON format: { "template": number[][], "baseline": number|null,
 *                         "tolerancia": number }
 * Score formula (same as testear_modelo.py):
 *   with baseline:  100 * (1 - (dist/baseline - 1) / (tolerancia - 1))
 *   without:        100 * (1 - dist / UMBRAL_FALLBACK_DTW)
 */
export async function crearMotorDinamica(sena) {
  const respuesta = await fetch(`/maestras_json/${sena.id}.json`);
  if (!respuesta.ok) {
    throw new Error(`No se encontró la plantilla maestra de "${sena.id}"`);
  }
  const { template: senaOro, baseline, tolerancia = 2.5 } = await respuesta.json();

  let buffer = [];

  function procesarFrame(video, t) {
    const { resultadosManos } = detectarFrame(video, t);
    const features = extraerFeaturesDinamicas(resultadosManos);

    buffer.push(features);
    if (buffer.length > SEQUENCE_LENGTH) buffer.shift();
    if (buffer.length < SEQUENCE_LENGTH) return { porcentaje: 0, manos: resultadosManos };

    const intento = normalizarSecuenciaDinamica(buffer);

    if (rangoDeMovimiento(intento) < UMBRAL_MOVIMIENTO_DTW) {
      return { porcentaje: 0, manos: resultadosManos };
    }

    const distancia = calcularDtw(senaOro, intento);

    let porcentaje;
    if (baseline) {
      const ratio = distancia / baseline;
      porcentaje = Math.max(0, Math.min(100, 100 * (1 - (ratio - 1) / (tolerancia - 1))));
    } else {
      porcentaje = Math.max(0, 100 * (1 - distancia / UMBRAL_FALLBACK_DTW));
    }

    return { porcentaje, manos: resultadosManos };
  }

  function resetear() {
    buffer = [];
  }

  function destruir() {
    buffer = [];
  }

  return { procesarFrame, resetear, destruir };
}
