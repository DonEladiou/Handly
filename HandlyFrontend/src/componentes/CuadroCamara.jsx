import { forwardRef, useEffect, useRef } from "react";
import Webcam from "react-webcam";
import { dibujarManos, dibujarRostro } from "../deteccion/dibujarLandmarks";

const estiloPanel = {
  flex: 1,
  minHeight: 280,
  maxHeight: "75vh",
  borderRadius: "var(--radio-panel)",
  backgroundColor: "var(--fondo-camara)",
  position: "relative",
  overflow: "hidden",
  boxShadow: "var(--sombra-panel)",
};

const estiloVideo = {
  width: "100%",
  height: "100%",
  objectFit: "cover",
};

const estiloBadge = {
  position: "absolute",
  top: 22,
  left: 22,
  zIndex: 10,
};

const estiloCanvas = {
  position: "absolute",
  inset: 0,
  width: "100%",
  height: "100%",
  pointerEvents: "none",
  zIndex: 5,
};

/**
 * Calcula las funciones toX/toY que mapean coordenadas normalizadas [0,1] de
 * MediaPipe a píxeles CSS del canvas, compensando el recorte de objectFit:cover.
 */
function crearMapper(videoW, videoH, cw, ch) {
  if (!videoW || !videoH || !cw || !ch) {
    return { toX: (x) => x * cw, toY: (y) => y * ch };
  }
  const scale = Math.max(cw / videoW, ch / videoH);
  const ox = (videoW * scale - cw) / 2;
  const oy = (videoH * scale - ch) / 2;
  return {
    toX: (x) => x * videoW * scale - ox,
    toY: (y) => y * videoH * scale - oy,
  };
}

/**
 * Panel de cámara del usuario. Muestra:
 * - El feed de la webcam (mirrored)
 * - Canvas overlay con landmarks (manos o regiones faciales)
 * - Overlay de mensaje de estado (cargando, error)
 * - Overlay de cuenta regresiva cuando cuentaRegresiva tiene valor (3, 2, 1)
 */
const CuadroCamara = forwardRef(function CuadroCamara(
  { estado, landmarksRef, modalidad, cuentaRegresiva },
  ref
) {
  const canvasRef = useRef(null);

  useEffect(() => {
    if (!landmarksRef) return;
    const canvas = canvasRef.current;
    if (!canvas) return;

    let raf;

    function dibujar() {
      const dpr = window.devicePixelRatio || 1;
      const cssW = canvas.offsetWidth;
      const cssH = canvas.offsetHeight;
      const physW = Math.round(cssW * dpr);
      const physH = Math.round(cssH * dpr);

      if (canvas.width !== physW || canvas.height !== physH) {
        canvas.width = physW;
        canvas.height = physH;
      }

      const ctx = canvas.getContext("2d");
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, cssW, cssH);

      const lm = landmarksRef.current;
      if (lm && cssW > 0 && cssH > 0) {
        const { toX, toY } = crearMapper(lm.videoW, lm.videoH, cssW, cssH);
        if (modalidad === "manos") {
          dibujarManos(ctx, lm.manos?.landmarks, toX, toY);
        } else if (modalidad === "rostro") {
          dibujarRostro(ctx, lm.rostro?.faceLandmarks, toX, toY);
        }
      }

      raf = requestAnimationFrame(dibujar);
    }

    raf = requestAnimationFrame(dibujar);
    return () => cancelAnimationFrame(raf);
  }, [landmarksRef, modalidad]);

  return (
    <div style={estiloPanel}>
      <span className="badge-pill" style={estiloBadge}>
        ● TU CÁMARA
      </span>

      <Webcam
        ref={ref}
        audio={false}
        mirrored
        style={estiloVideo}
        videoConstraints={{ facingMode: "user" }}
      />

      <canvas ref={canvasRef} style={estiloCanvas} />

      {/* Overlay de cuenta regresiva */}
      {cuentaRegresiva != null && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            background: "rgba(0, 0, 0, 0.35)",
            zIndex: 15,
          }}
        >
          <span
            style={{
              fontSize: "clamp(5rem, 18vw, 9rem)",
              fontWeight: 900,
              color: "#ffffff",
              lineHeight: 1,
              textShadow: "0 4px 24px rgba(0,0,0,0.5)",
              userSelect: "none",
            }}
          >
            {cuentaRegresiva}
          </span>
        </div>
      )}

      {/* Overlay de estado (cargando / error) */}
      {estado ? (
        <div
          style={{
            position: "absolute",
            inset: 0,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            background: "rgba(59, 0, 201, 0.55)",
            color: "#ffffff",
            fontWeight: 700,
            fontSize: "1.05rem",
            textAlign: "center",
            padding: 24,
            zIndex: 20,
          }}
        >
          {estado}
        </div>
      ) : null}
    </div>
  );
});

export default CuadroCamara;
