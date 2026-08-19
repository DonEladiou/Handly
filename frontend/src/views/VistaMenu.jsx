import { Link } from "react-router-dom";
import { useCatalogo } from "../hooks/useCatalogo";

const estiloHero = {
  textAlign: "center",
  padding: "56px 24px 24px",
};

const estiloGrid = {
  flex: 1,
  display: "flex",
  flexWrap: "wrap",
  justifyContent: "center",
  alignItems: "flex-start",
  gap: 28,
  padding: "16px 30px 60px",
};

const estiloTarjeta = {
  width: 280,
  background: "var(--blanco)",
  borderRadius: "var(--radio-panel)",
  boxShadow: "var(--sombra-panel)",
  padding: 28,
  display: "flex",
  flexDirection: "column",
  gap: 14,
  textDecoration: "none",
  color: "inherit",
  transition: "transform 0.15s ease, box-shadow 0.15s ease",
};

/**
 * Menú principal: tres tarjetas de módulo (Letras / Expresiones / Palabras),
 * responsive — se reordenan en grid y se apilan en pantallas angostas.
 */
export default function VistaMenu() {
  const { modulos, estado, error } = useCatalogo();

  return (
    <div className="layout-pantalla-completa">
      <section style={estiloHero}>
        <span className="badge-pill">HANDLY · PRÁCTICA</span>
        <h1 style={{ color: "var(--azul-profundo)", fontSize: "2.2rem", margin: "14px 0 6px" }}>
          ¿Qué quieres practicar hoy?
        </h1>
        <p style={{ color: "var(--gris-texto)", margin: 0 }}>
          Elige un módulo y luego una seña para practicarla frente a tu cámara.
        </p>
      </section>

      {estado === "cargando" && (
        <p style={{ textAlign: "center", color: "var(--gris-texto)" }}>Cargando módulos…</p>
      )}
      {estado === "error" && (
        <p style={{ textAlign: "center", color: "var(--gris-texto)" }}>
          No se pudo cargar el catálogo: {error}
        </p>
      )}

      <div style={estiloGrid}>
        {modulos.map((modulo) => {
          if (!modulo.disponible) {
            return (
              <div key={modulo.id} style={{ ...estiloTarjeta, opacity: 0.55, cursor: "not-allowed" }}>
                <span className="badge-pill" style={{ alignSelf: "flex-start", backgroundColor: "var(--gris-texto)" }}>
                  Próximamente
                </span>
                <h2 style={{ margin: 0, color: "var(--azul-profundo)", fontSize: "1.5rem" }}>{modulo.titulo}</h2>
                <p style={{ margin: 0, color: "var(--gris-texto)", fontSize: "0.95rem", lineHeight: 1.4 }}>
                  {modulo.descripcion}
                </p>
                <span style={{ color: "var(--gris-texto)", fontWeight: 700, marginTop: "auto" }}>
                  No disponible
                </span>
              </div>
            );
          }

          return (
            <Link
              key={modulo.id}
              to={`/modulo/${modulo.id}`}
              style={estiloTarjeta}
              onMouseEnter={(e) => {
                e.currentTarget.style.transform = "translateY(-4px)";
                e.currentTarget.style.boxShadow = "0 14px 22px rgba(129,75,252,0.25)";
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.transform = "translateY(0)";
                e.currentTarget.style.boxShadow = "var(--sombra-panel)";
              }}
            >
              <span className="badge-pill" style={{ alignSelf: "flex-start" }}>
                {modulo.senas.length} señas
              </span>
              <h2 style={{ margin: 0, color: "var(--azul-profundo)", fontSize: "1.5rem" }}>{modulo.titulo}</h2>
              <p style={{ margin: 0, color: "var(--gris-texto)", fontSize: "0.95rem", lineHeight: 1.4 }}>
                {modulo.descripcion}
              </p>
              <span style={{ color: "var(--purpura)", fontWeight: 700, marginTop: "auto" }}>
                Comenzar →
              </span>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
