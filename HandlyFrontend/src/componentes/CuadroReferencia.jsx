import { useState, useRef } from "react";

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
 * Panel de referencia: carga dinámicamente el recurso de ejemplo según la seña
 * activa. Soporta tanto video (/videos/<id>.mp4) como imagen
 * (/videos/<id>.jpg) según `sena.esImagen`. Si el archivo no existe (proyecto
 * sin recursos cargados aún), muestra un placeholder en vez de un elemento
 * roto — sin errores en consola.
 */
export default function CuadroReferencia({ sena }) {
  const [mediaDisponible, setMediaDisponible] = useState(true);
  const [timestamp, setTimestamp] = useState(Date.now());
  const videoRef = useRef(null);

  const handleReplay = () => {
    if (sena.esImagen) {
      setTimestamp(Date.now());
      setMediaDisponible(true);
    } else {
      if (videoRef.current) {
        videoRef.current.currentTime = 0;
        videoRef.current.play();
      }
    }
  };

  const estiloBoton = {
    position: "absolute",
    bottom: 16,
    right: 16,
    padding: "8px 16px",
    backgroundColor: "var(--purpura)",
    color: "white",
    border: "none",
    borderRadius: "20px",
    cursor: "pointer",
    fontWeight: "bold",
    zIndex: 20,
    boxShadow: "0 4px 6px rgba(0,0,0,0.1)",
    display: "flex",
    alignItems: "center",
    gap: "6px"
  };

  return (
    <div style={estiloPanel}>
      <div style={estiloSeccionVideo}>
        <span className="badge-pill" style={estiloBadge}>
          ★ EJEMPLO
        </span>
        {mediaDisponible ? (
          sena.esImagen ? (
            <>
              <img
                key={sena.media}
                style={estiloVideo}
                src={`${sena.media}?t=${timestamp}`}
                alt={`Ejemplo de la seña ${sena.nombre}`}
                onError={() => setMediaDisponible(false)}
              />
              <button onClick={handleReplay} style={estiloBoton}>
                Recargar
              </button>
            </>
          ) : (
            <>
              <video
                ref={videoRef}
                key={sena.media}
                style={estiloVideo}
                src={sena.media}
                autoPlay
                muted
                playsInline
                onError={() => setMediaDisponible(false)}
              />
              <button onClick={handleReplay} style={estiloBoton}>
                Repetir
              </button>
            </>
          )
        ) : (
          <div style={estiloPlaceholder}>
            <span style={{ fontSize: "2rem" }}>{sena.esImagen ? "🖼️" : "🎬"}</span>
            <strong>
              {sena.esImagen ? "Imagen" : "Video"} de referencia no disponible todavía
            </strong>
            <span style={{ fontSize: "0.85rem", color: "var(--gris-texto)" }}>
              Agrega <code>{sena.media}</code> en <code>web/public</code> para mostrarlo aquí.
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
