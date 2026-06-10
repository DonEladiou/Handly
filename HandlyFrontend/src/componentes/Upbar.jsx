import { useNavigate } from "react-router-dom";

const estiloBarra = {
  height: 70,
  flexShrink: 0,
  display: "flex",
  alignItems: "center",
  justifyContent: "space-between",
  padding: "0 30px",
  background: "linear-gradient(90deg, var(--purpura-suave), var(--cian-suave))",
  color: "#ffffff",
};

const estiloBotonVolver = {
  width: 40,
  height: 40,
  borderRadius: "50%",
  background: "rgba(255,255,255,0.25)",
  color: "#ffffff",
  fontSize: "1.1rem",
  fontWeight: 700,
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
  transition: "background-color 0.2s ease, color 0.2s ease",
};

const estiloTitulo = {
  margin: 0,
  fontSize: "1.3rem",
  fontWeight: 800,
  letterSpacing: "-0.4px",
  textAlign: "center",
  flex: 1,
};

/**
 * Barra superior reutilizable: botón "volver", título central y badge opcional
 * a la derecha (p.ej. el nombre de la seña activa). El destino del botón
 * "volver" se pasa explícitamente para no asumir el historial del navegador.
 */
export default function Upbar({ titulo, badge, volverA = "/" }) {
  const navigate = useNavigate();

  return (
    <header style={estiloBarra}>
      <button
        type="button"
        aria-label="Volver al menú principal"
        title="Volver al menú principal"
        style={estiloBotonVolver}
        onClick={() => navigate(volverA)}
        onMouseEnter={(e) => {
          e.currentTarget.style.backgroundColor = "#ffffff";
          e.currentTarget.style.color = "var(--purpura)";
        }}
        onMouseLeave={(e) => {
          e.currentTarget.style.backgroundColor = "rgba(255,255,255,0.25)";
          e.currentTarget.style.color = "#ffffff";
        }}
      >
        ←
      </button>
      <h1 style={estiloTitulo}>{titulo}</h1>
      <div style={{ minWidth: 40, display: "flex", justifyContent: "flex-end" }}>
        {badge ? <span className="badge-pill">{badge}</span> : null}
      </div>
    </header>
  );
}
