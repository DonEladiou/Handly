import { useState } from "react";

const estiloPanel = {
  flex: 1,
  minHeight: 280,
  maxHeight: "75vh",
  borderRadius: "var(--radio-panel)",
  position: "relative",
  display: "flex",
  flexDirection: "column",
  gap: 6,
};

const estiloSeccionVideo = {
  flex: 1,
  position: "relative",
  overflow: "hidden",
  borderRadius: "var(--radio-panel) var(--radio-panel) 0 0",
  backgroundColor: "#e9e4f9",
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

const estiloPlaceholder = {
  position: "absolute",
  inset: 0,
  display: "flex",
  flexDirection: "column",
  alignItems: "center",
  justifyContent: "center",
  gap: 8,
  color: "var(--purpura)",
  textAlign: "center",
  padding: 24,
};

const estiloSeccionTexto = {
  backgroundColor: "var(--blanco)",
  borderRadius: "var(--radio-seccion)",
  padding: 20,
  boxShadow: "var(--sombra-panel)",
};

/**
 * Panel de referencia: carga dinámicamente /videos/<id>.mp4 según la seña
 * activa. Si el archivo no existe (proyecto sin videos cargados aún), muestra
 * un placeholder en vez de un <video> roto — sin errores en consola.
 */
export default function CuadroReferencia({ sena }) {
  const [videoDisponible, setVideoDisponible] = useState(true);

  return (
    <div style={estiloPanel}>
      <div style={estiloSeccionVideo}>
        <span className="badge-pill" style={estiloBadge}>
          ★ EJEMPLO
        </span>
        {videoDisponible ? (
          <video
            key={sena.video}
            style={estiloVideo}
            src={sena.video}
            autoPlay
            loop
            muted
            playsInline
            onError={() => setVideoDisponible(false)}
          />
        ) : (
          <div style={estiloPlaceholder}>
            <span style={{ fontSize: "2rem" }}>🎬</span>
            <strong>Video de referencia no disponible todavía</strong>
            <span style={{ fontSize: "0.85rem", color: "var(--gris-texto)" }}>
              Agrega <code>{sena.video}</code> en <code>web/public</code> para mostrarlo aquí.
            </span>
          </div>
        )}
      </div>
      <div style={estiloSeccionTexto}>
        <span style={{ color: "var(--cian)", fontSize: "0.8rem", fontWeight: 700, letterSpacing: "0.5px" }}>
          SEÑA A PRACTICAR
        </span>
        <h2 style={{ margin: "4px 0", color: "var(--azul-profundo)", fontSize: "1.4rem" }}>{sena.nombre}</h2>
        <p style={{ margin: 0, color: "var(--gris-texto)", fontSize: "0.95rem", lineHeight: 1.4 }}>
          {sena.descripcion}
        </p>
      </div>
    </div>
  );
}
