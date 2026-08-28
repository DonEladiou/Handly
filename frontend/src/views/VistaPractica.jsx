import { useRef, useEffect } from "react";
import CuadroCamara from "../components/CuadroCamara";
import CuadroReferencia from "../components/CuadroReferencia";
import BarraProgreso from "../components/BarraProgreso";
import { usePracticaSena, UMBRAL_APROBACION_PRACTICA } from "../deteccion/usePracticaSena";
import { MODALIDAD } from "../data/modulos";

const estiloContenido = {
  flex: 1,
  display: "flex",
  flexWrap: "wrap",
  gap: 24,
  padding: "20px 30px",
  alignItems: "stretch",
  minHeight: 0,
};

const estiloZonaAccion = {
  flexShrink: 0,
  padding: "0 30px 28px",
};

const estiloAvisoNegativo = {
  textAlign: "center",
  color: "#d32f2f",
  fontWeight: 700,
  background: "rgba(211, 47, 47, 0.12)",
  borderRadius: "var(--radio-seccion)",
  padding: "12px 18px",
  width: "fit-content",
  maxWidth: "100%",
  margin: "12px auto 0",
};

const MENSAJES_ESTADO = {
  cargando: "Cargando modelo y cámara…",
  "sin-camara": "No se pudo acceder a la cámara. Revisa los permisos del navegador.",
  error: "Ocurrió un problema iniciando la detección. Intenta recargar la página.",
};

export default function VistaPractica({ sena, onVolver, onAprobado }) {
  const webcamRef = useRef(null);
  const {
    estado, fase, cuenta,
    porcentaje, resultado, progresoGrabacion,
    aprobado, mensaje, avisoExpresion, rostroDetectado, rostroFaltante, landmarksRef,
    iniciar, reintentar,
  } = usePracticaSena(sena, webcamRef, true);

  // Llamar onAprobado cuando el usuario pasa la seña
  useEffect(() => {
    if (fase === "resultado" && aprobado && onAprobado) {
      onAprobado(resultado);
    }
  }, [fase, aprobado, resultado, onAprobado]);

  const avisarSinRostro =
    sena.modalidad === MODALIDAD.ROSTRO &&
    !rostroDetectado &&
    (fase === "contando" || fase === "grabando");

  const estadoCamara =
    estado === "cargando" || estado === "sin-camara" || estado === "error"
      ? MENSAJES_ESTADO[estado]
      : null;

  return (
    <>
      <div style={estiloContenido}>
        <CuadroCamara
          ref={webcamRef}
          estado={estadoCamara}
          landmarksRef={landmarksRef}
          modalidad={sena.modalidad}
          cuentaRegresiva={fase === "contando" ? cuenta : null}
        />
        <CuadroReferencia sena={sena} />
      </div>

      <div style={estiloZonaAccion}>
        {/* ── Cargando / error ── */}
        {estado !== "listo" && (
          <p style={{ textAlign: "center", color: "var(--gris-texto)", margin: 0 }}>
            {MENSAJES_ESTADO[estado]}
          </p>
        )}

        {/* ── Esperando: botón iniciar ── */}
        {estado === "listo" && fase === "esperando" && (
          <div style={{ display: "flex", justifyContent: "center" }}>
            <button type="button" className="boton-primario" onClick={iniciar}>
              ▶&nbsp; Iniciar seña
            </button>
          </div>
        )}

        {/* ── Contando: animación de preparación ── */}
        {estado === "listo" && fase === "contando" && (
          <div style={{ textAlign: "center", padding: "4px 0" }}>
            <p style={{ margin: 0, color: "var(--gris-texto)", fontWeight: 600, fontSize: "1.1rem" }}>
              Prepárate…
            </p>
          </div>
        )}

        {/* ── Aviso: rostro no detectado en cámara (módulo Expresiones) ── */}
        {estado === "listo" && avisarSinRostro && (
          <div style={{ ...estiloAvisoNegativo, maxWidth: 640, margin: "8px auto 0" }}>
            No se detectó el rostro en cámara
          </div>
        )}

        {/* ── Grabando: solo barra de tiempo, sin porcentaje en vivo ── */}
        {estado === "listo" && fase === "grabando" && (
          <div style={{ maxWidth: 640, margin: "0 auto" }}>
            <div style={{
              width: "100%",
              height: 22,
              borderRadius: "var(--radio-pill)",
              backgroundColor: "#e9e4f9",
              overflow: "hidden",
              boxShadow: "inset 0 2px 4px rgba(0,0,0,0.08)",
            }}>
              <div style={{
                width: `${Math.round(progresoGrabacion * 100)}%`,
                height: "100%",
                backgroundColor: "var(--purpura)",
                transition: "width 0.1s linear",
              }} />
            </div>
            <p style={{ textAlign: "center", margin: "10px 0 0", color: "var(--gris-texto)", fontWeight: 600 }}>
              Realizando seña…
            </p>
          </div>
        )}

        {/* ── Resultado ── */}
        {estado === "listo" && fase === "resultado" && (
          <div>
            <BarraProgreso
              porcentaje={resultado}
              aprobado={aprobado}
              mensaje={mensaje ?? "Mejor coincidencia lograda"}
            />

            {/* Animación de puntos obtenidos */}
            {aprobado && sena.puntos > 0 && (
              <div style={{
                animation: "popIn 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards",
                textAlign: "center",
                background: "var(--purpura)",
                color: "white",
                padding: "15px 30px",
                borderRadius: "30px",
                fontSize: "1.5rem",
                fontWeight: "bold",
                margin: "20px auto 0",
                width: "fit-content",
                boxShadow: "0 10px 20px rgba(119, 85, 204, 0.3)",
              }}>
                ⭐ +{sena.puntos} Puntos Obtenidos
                <style>{`
                  @keyframes popIn {
                    0% { opacity: 0; transform: scale(0.5) translateY(20px); }
                    100% { opacity: 1; transform: scale(1) translateY(0); }
                  }
                `}</style>
              </div>
            )}

            {rostroFaltante && (
              <div style={estiloAvisoNegativo}>
                No se detectó el rostro en cámara
              </div>
            )}
            {!rostroFaltante && avisoExpresion && (
              <div style={estiloAvisoNegativo}>
                {avisoExpresion}
              </div>
            )}
            {!aprobado && sena.modalidad !== MODALIDAD.ROSTRO && (
              <div style={estiloAvisoNegativo}>
                Seña incorrecta, coincidencia ≤ {UMBRAL_APROBACION_PRACTICA}%
              </div>
            )}
            <div
              style={{
                display: "flex",
                gap: 12,
                justifyContent: "center",
                marginTop: 18,
              }}
            >
              <button
                type="button"
                className="boton-secundario"
                onClick={reintentar}
              >
                ↺&nbsp; Reintentar
              </button>
              <button
                type="button"
                className="boton-primario"
                onClick={onVolver}
              >
                ←&nbsp; Volver
              </button>
            </div>
          </div>
        )}
      </div>
    </>
  );
}
