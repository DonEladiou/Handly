import * as tf from "@tensorflow/tfjs";
import { RUTA_TFJS } from "../data/modulos";
import {
  extraerLandmarks,
  aplicarMascara,
  aplicarWeighting,
  SEQUENCE_LENGTH,
  FEATURE_SIZE,
} from "./features";
import { detectarFrame } from "./landmarks";

const HAND_WEIGHT = 5.0;
const VENTANA_SUAVIZADO = 3;

/**
 * Crea el motor de práctica para una seña estática (LSTM): replica el frame
 * 30 veces (igual que testear_modelo.py: `np.tile(lm, (SEQUENCE_LENGTH,1))`),
 * predice con el mismo modelo TF.js de la modalidad, y expone como % de
 * coincidencia la confianza que el modelo asigna a la clase de la seña
 * activa — la misma señal que usa el debounce de escritorio (UMBRAL_EXITO),
 * solo que aquí se muestra continuamente en una barra en vez de exigir
 * 85% sostenido durante 8 frames.
 */
export async function crearMotorEstatica(sena) {
  const rutaModelo = RUTA_TFJS[sena.modalidad];
  const directorio = rutaModelo.slice(0, rutaModelo.lastIndexOf("/"));

  const [modelo, clasesResp] = await Promise.all([
    tf.loadLayersModel(rutaModelo),
    fetch(`${directorio}/clases.json`),
  ]);
  const { clases } = await clasesResp.json();
  const indiceObjetivo = clases.indexOf(sena.id);
  if (indiceObjetivo === -1) {
    modelo.dispose();
    throw new Error(`La clase "${sena.id}" no existe en ${directorio}/clases.json`);
  }

  const historialPorClase = clases.map(() => []);
  let contadorFrames = 0;

  function procesarFrame(video, t) {
    const { resultadosManos, resultadosRostro } = detectarFrame(video, t);

    // Solo se infiere si hay landmarks relevantes para la modalidad — sin esto,
    // el vector de ceros (nada en cámara) puede clasificarse con alta confianza
    // como una letra cualquiera ("falso positivo"), igual que en testear_modelo.py.
    const hayManos = (resultadosManos?.landmarks?.length ?? 0) > 0;
    const hayCara = (resultadosRostro?.faceLandmarks?.length ?? 0) > 0;
    const hayDeteccion =
      sena.modalidad === "manos" ? hayManos :
      sena.modalidad === "rostro" ? hayCara :
      hayManos && hayCara;

    let probs = null;
    if (hayDeteccion) {
      const crudo = extraerLandmarks(resultadosManos, resultadosRostro);
      const enmascarado = aplicarMascara(crudo, sena.modalidad);
      const ponderado = aplicarWeighting(enmascarado, sena.modalidad, HAND_WEIGHT);

      probs = tf.tidy(() => {
        const base = tf.tensor2d(ponderado, [1, FEATURE_SIZE]);
        const entrada = base.tile([SEQUENCE_LENGTH, 1]).reshape([1, SEQUENCE_LENGTH, FEATURE_SIZE]);
        return modelo.predict(entrada).dataSync();
      });
    }

    // Suavizado por clase (misma ventana que antes, generalizada a todas las
    // clases) para poder reportar no solo la confianza de la seña objetivo,
    // sino también cuál otra expresión está detectando el modelo.
    const porcentajesPorClase = clases.map((_, i) => {
      const hist = historialPorClase[i];
      hist.push(probs ? probs[i] : 0);
      if (hist.length > VENTANA_SUAVIZADO) hist.shift();
      const promedio = hist.reduce((a, b) => a + b, 0) / hist.length;
      return promedio * 100;
    });

    // [DEBUG TEMPORAL] cada ~30 frames: ¿se detectan manos/rostro?, ¿qué
    // confianza asigna el modelo a cada clase? — para diagnosticar si el
    // problema es de detección (manos no llegan) o de confianza del modelo.
    contadorFrames += 1;
    if (contadorFrames % 30 === 0) {
      const manos = (resultadosManos?.landmarks ?? []).map((_, i) => {
        return resultadosManos.handednesses?.[i]?.[0]?.categoryName ?? "?";
      });
      const ranking = probs
        ? clases.map((nombre, i) => `${nombre}=${(probs[i] * 100).toFixed(1)}%`).join(", ")
        : "(sin inferencia — no hay manos/rostro para esta modalidad)";
      console.log(
        `[motorEstatica:${sena.id}] manos=[${manos.join(", ") || "ninguna"}] ` +
        `cara=${resultadosRostro?.faceLandmarks?.length ? "sí" : "no"} ` +
        `| confianzas: ${ranking}`
      );
    }

    return {
      porcentaje: porcentajesPorClase[indiceObjetivo],
      porcentajesPorClase,
      manos: resultadosManos,
      rostro: resultadosRostro,
    };
  }

  function resetear() {
    historialPorClase.forEach((h) => { h.length = 0; });
  }

  function destruir() {
    modelo.dispose();
    historialPorClase.forEach((h) => { h.length = 0; });
  }

  return { procesarFrame, resetear, destruir, clases, indiceObjetivo };
}
