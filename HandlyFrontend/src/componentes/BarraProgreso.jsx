const UMBRAL_APROBACION = 60;

const estiloContenedor = {
  width: "100%",
  maxWidth: 640,
  margin: "0 auto",
  display: "flex",
  flexDirection: "column",
  gap: 8,
};

const estiloPista = {
  width: "100%",
  height: 22,
  borderRadius: "var(--radio-pill)",
  backgroundColor: "#e9e4f9",
  overflow: "hidden",
  boxShadow: "inset 0 2px 4px rgba(0,0,0,0.08)",
};

function colorBarra(porcentaje) {
  if (porcentaje >= UMBRAL_APROBACION) return "#2fbf71";
  if (porcentaje >= 35) return "var(--purpura)";
  return "var(--cian)";
}

/**
 * Barra de % de coincidencia en tiempo real con corte de aprobación al 60%
 * (criterio del modo práctica web — distinto del debouncing/tiers de escritorio,
 * pero alimentado por el mismo motor de inferencia/DTW).
 */
export default function BarraProgreso({ porcentaje, aprobado, mensaje }) {
  const valor = Math.max(0, Math.min(100, Math.round(porcentaje)));

  return (
    <div style={estiloContenedor}>
      <div style={estiloPista}>
        <div
          style={{
            width: `${valor}%`,
            height: "100%",
            backgroundColor: colorBarra(valor),
            transition: "width 0.15s ease, background-color 0.15s ease",
          }}
        />
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <span style={{ color: "var(--gris-texto)", fontSize: "0.9rem", fontWeight: 600 }}>
          {mensaje ?? "Coincidencia con la seña"}
        </span>
        <span style={{ color: "var(--azul-profundo)", fontWeight: 800 }}>{valor}%</span>
      </div>
      {aprobado ? (
        <div
          style={{
            marginTop: 4,
            background: "rgba(31, 143, 85, 0.12)",
            color: "#1f8f55",
            fontWeight: 700,
            borderRadius: "var(--radio-seccion)",
            padding: "12px 18px",
            textAlign: "center",
          }}
        >
          ✓ ¡Bien hecho! Coincidencia ≥ {UMBRAL_APROBACION}%
        </div>
      ) : null}
    </div>
  );
}

export { UMBRAL_APROBACION };
