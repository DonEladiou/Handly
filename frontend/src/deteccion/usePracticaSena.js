import { useCallback, useEffect, useRef, useState } from "react";
import { TIPO, MODALIDAD, nombreLegible } from "../data/modulos";
import { crearMotorEstatica } from "./motorEstatica";
import { iniciarLandmarker, detenerLandmarker, detectarFrame } from "./landmarks";
import { crearConexionPractica } from "./conexionServidor";

export const UMBRAL_APROBACION_PRACTICA = 60;

// Ventana de grabación para señas estáticas (LSTM local).
const MS_GRABACION_ESTATICA = 2000;

/**
 * Flujo de práctica con botón de inicio:
 *   esperando → contando (3-2-1) → grabando → resultado
 *
 * Señas DINÁMICAS (módulo Palabras): el scoring lo hace servidor.py vía
 * WebSocket (SignRecorder, seq_len=50, tolerancia=2.5 — misma fidelidad que
 * practicar.py). En paralelo se usa el HandLandmarker local solo para dibujar
 * el trackeo de manos en pantalla (igual que Letras/Expresiones); se espera
 * a que la cámara esté lista, se cuenta 3-2-1 y se delega la
 * grabación/evaluación a conexionServidor.
 *
 * Señas ESTÁTICAS (Letras/Expresiones): usan el motor TF.js local
 * (crearMotorEstatica), sin cambios respecto a su implementación previa.
 */
export function usePracticaSena(sena, videoRef, activo) {
  const [estado, setEstado] = useState("cargando"); // cargando | listo | sin-camara | error
  const [fase, setFase] = useState("esperando");    // esperando | contando | grabando | resultado
  const [cuenta, setCuenta] = useState(3);
  const [porcentaje, setPorcentaje] = useState(0);      // live durante grabando (estáticas)
  const [resultado, setResultado] = useState(0);          // mejor % / score al terminar
  const [aprobado, setAprobado] = useState(false);
  const [progresoGrabacion, setProgresoGrabacion] = useState(0); // 0..1
  const [mensaje, setMensaje] = useState(null); // motivo de rechazo de servidor.py, si aplica
  const [avisoExpresion, setAvisoExpresion] = useState(null); // expresión incorrecta detectada (módulo Expresiones)
  const [rostroDetectado, setRostroDetectado] = useState(true); // módulo Expresiones: ¿hay rostro en cámara?
  const [rostroFaltante, setRostroFaltante] = useState(false); // módulo Expresiones: ¿faltó el rostro durante la grabación?

  const motorRef = useRef(null);
  const conexionRef = useRef(null);
  const rafRef = useRef(null);
  const montadoRef = useRef(true);
  const landmarksRef = useRef(null);

  // Refs de flujo (no disparan re-render)
  const faseRef = useRef("esperando");
  const mejorRef = useRef(0);
  const mejorPorClaseRef = useRef(null);
  const clasesRef = useRef(null);
  const indiceObjetivoRef = useRef(-1);
  const inicioRef = useRef(0);
  const rostroFaltanteRef = useRef(false);

  const esDinamica = sena.tipo === TIPO.DINAMICA;

  // ── Carga del motor + loop RAF ────────────────────────────────────────────
  useEffect(() => {
    montadoRef.current = true;
    setEstado("cargando");
    setFase("esperando");
    faseRef.current = "esperando";
    setPorcentaje(0);
    setResultado(0);
    setAprobado(false);
    setProgresoGrabacion(0);
    setMensaje(null);
    setAvisoExpresion(null);
    setRostroDetectado(true);
    setRostroFaltante(false);
    rostroFaltanteRef.current = false;
    mejorRef.current = 0;
    mejorPorClaseRef.current = null;

    if (!activo) return undefined;

    let cancelado = false;

    if (esDinamica) {
      conexionRef.current = crearConexionPractica();

      // El scoring corre del lado de servidor.py (sin cambios). Para mostrar
      // el trackeo de manos en pantalla (igual que Letras/Expresiones) usamos
      // el HandLandmarker local solo con fines visuales.
      function bucleVisual() {
        const video = videoRef.current?.video;
        if (video && video.readyState >= 2) {
          const { resultadosManos } = detectarFrame(video, performance.now());
          landmarksRef.current = {
            manos: resultadosManos,
            rostro: null,
            videoW: video.videoWidth,
            videoH: video.videoHeight,
          };
        }
        rafRef.current = requestAnimationFrame(bucleVisual);
      }

      function esperarCamara() {
        if (cancelado) return;
        const video = videoRef.current?.video;
        if (video && video.readyState >= 2) {
          if (!montadoRef.current) return;
          setEstado("listo");
          bucleVisual();
          return;
        }
        rafRef.current = requestAnimationFrame(esperarCamara);
      }

      iniciarLandmarker()
        .catch((err) => console.error("[usePracticaSena] no se pudo iniciar landmarker:", err))
        .finally(() => esperarCamara());

      return () => {
        cancelado = true;
        montadoRef.current = false;
        if (rafRef.current) cancelAnimationFrame(rafRef.current);
        conexionRef.current?.cerrar();
        conexionRef.current = null;
      };
    }

    async function preparar() {
      try {
        const motor = await crearMotorEstatica(sena);
        if (cancelado) { motor.destruir?.(); return; }
        motorRef.current = motor;
        clasesRef.current = motor.clases;
        indiceObjetivoRef.current = motor.indiceObjetivo;
        mejorPorClaseRef.current = motor.clases.map(() => 0);
        await iniciarLandmarker();
        if (!montadoRef.current || cancelado) return;
        setEstado("listo");
        bucle();
      } catch (err) {
        console.error("[usePracticaSena] no se pudo iniciar:", err);
        if (montadoRef.current) setEstado("error");
      }
    }

    function bucle() {
      const video = videoRef.current?.video;
      if (video && video.readyState >= 2 && motorRef.current) {
        const res = motorRef.current.procesarFrame(video, performance.now());
        if (res) {
          // Siempre actualizar landmarks (visualización continua)
          landmarksRef.current = {
            manos: res.manos ?? null,
            rostro: res.rostro ?? null,
            videoW: video.videoWidth,
            videoH: video.videoHeight,
          };

          // Módulo Expresiones: avisar en vivo si no hay rostro en cámara.
          if (sena.modalidad === MODALIDAD.ROSTRO) {
            const detectado = (res.rostro?.faceLandmarks?.length ?? 0) > 0;
            setRostroDetectado(detectado);
            if (faseRef.current === "grabando" && !detectado) {
              rostroFaltanteRef.current = true;
            }
          }

          // Scoring solo durante la ventana de grabación (sin mostrar % en vivo)
          if (faseRef.current === "grabando") {
            const v = Math.max(0, Math.min(100, res.porcentaje));
            if (v > mejorRef.current) mejorRef.current = v;
            if (res.porcentajesPorClase && mejorPorClaseRef.current) {
              res.porcentajesPorClase.forEach((p, i) => {
                const pv = Math.max(0, Math.min(100, p));
                if (pv > mejorPorClaseRef.current[i]) mejorPorClaseRef.current[i] = pv;
              });
            }
            const elapsed = performance.now() - inicioRef.current;
            setProgresoGrabacion(Math.min(1, elapsed / MS_GRABACION_ESTATICA));
          }
        }
      }
      rafRef.current = requestAnimationFrame(bucle);
    }

    preparar();

    return () => {
      cancelado = true;
      montadoRef.current = false;
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      motorRef.current?.destruir?.();
      motorRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sena.id, activo]);

  useEffect(() => () => { detenerLandmarker(); }, []);

  // ── Acciones ──────────────────────────────────────────────────────────────

  const iniciar = useCallback(() => {
    if (faseRef.current !== "esperando") return;
    faseRef.current = "contando";
    setFase("contando");
    setCuenta(3);
    setMensaje(null);

    let c = 3;
    const iv = setInterval(() => {
      c -= 1;
      setCuenta(c);
      if (c <= 0) {
        clearInterval(iv);
        mejorRef.current = 0;
        if (mejorPorClaseRef.current) mejorPorClaseRef.current.fill(0);
        setAvisoExpresion(null);
        rostroFaltanteRef.current = false;
        inicioRef.current = performance.now();
        faseRef.current = "grabando";
        setFase("grabando");
        setPorcentaje(0);
        setProgresoGrabacion(0);

        if (esDinamica) {
          conexionRef.current?.iniciarGrabacion(sena.id, videoRef, {
            onProgreso: (progreso) => {
              if (!montadoRef.current) return;
              setProgresoGrabacion(progreso);
            },
            onResultado: (score, texto) => {
              if (!montadoRef.current) return;
              const valor = score ?? 0;
              faseRef.current = "resultado";
              setResultado(valor);
              setAprobado(valor >= UMBRAL_APROBACION_PRACTICA);
              // Si servidor.py rechazó la grabación (sin score), mostramos el motivo.
              setMensaje(score == null && texto ? texto : null);
              setFase("resultado");
            },
            onError: () => {
              if (!montadoRef.current) return;
              faseRef.current = "resultado";
              setResultado(0);
              setAprobado(false);
              setMensaje("No se pudo conectar con servidor.py. Intenta de nuevo.");
              setFase("resultado");
            },
          });
        } else {
          setTimeout(() => {
            if (!montadoRef.current) return;
            const mejor = mejorRef.current;
            const aprob = mejor >= UMBRAL_APROBACION_PRACTICA;
            faseRef.current = "resultado";
            setResultado(mejor);
            setAprobado(aprob);
            setRostroFaltante(sena.modalidad === MODALIDAD.ROSTRO && rostroFaltanteRef.current);

            // Módulo Expresiones: si no se alcanzó el umbral, indicar qué otra
            // expresión detectó el modelo con mayor confianza.
            if (!aprob && sena.modalidad === MODALIDAD.ROSTRO && mejorPorClaseRef.current) {
              let iMax = -1;
              mejorPorClaseRef.current.forEach((p, i) => {
                if (i === indiceObjetivoRef.current) return;
                if (iMax === -1 || p > mejorPorClaseRef.current[iMax]) iMax = i;
              });
              if (iMax !== -1 && mejorPorClaseRef.current[iMax] > 0) {
                const nombreDetectada = nombreLegible(clasesRef.current[iMax]);
                const pct = Math.round(mejorPorClaseRef.current[iMax]);
                setAvisoExpresion(
                  `Expresión incorrecta, se está realizando esta expresión: ${nombreDetectada} (${pct}%)`
                );
              } else {
                setAvisoExpresion(null);
              }
            } else {
              setAvisoExpresion(null);
            }

            setFase("resultado");
          }, MS_GRABACION_ESTATICA);
        }
      }
    }, 1000);
  }, [esDinamica, sena.id, sena.modalidad, videoRef]);

  const reintentar = useCallback(() => {
    motorRef.current?.resetear?.();
    faseRef.current = "esperando";
    setFase("esperando");
    setPorcentaje(0);
    setResultado(0);
    setAprobado(false);
    setProgresoGrabacion(0);
    setMensaje(null);
    setAvisoExpresion(null);
    setRostroFaltante(false);
    rostroFaltanteRef.current = false;
    mejorRef.current = 0;
    if (mejorPorClaseRef.current) mejorPorClaseRef.current.fill(0);
  }, []);

  return {
    estado, fase, cuenta,
    porcentaje, resultado, progresoGrabacion,
    aprobado, mensaje, avisoExpresion, rostroDetectado, rostroFaltante, landmarksRef,
    iniciar, reintentar,
  };
}
