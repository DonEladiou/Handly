import { Link, useNavigate, useParams } from "react-router-dom";
import Upbar from "../components/Upbar";
import { useCatalogo } from "../hooks/useCatalogo";

const estiloFinal = {
  flex: 1,
  display: "flex",
  flexDirection: "column",
  alignItems: "center",
  justifyContent: "center",
  textAlign: "center",
  gap: 18,
  padding: 32,
};

const estiloIntro = {
  textAlign: "center",
  padding: "32px 24px 8px",
};

const estiloGrid = {
  flex: 1,
  display: "flex",
  flexWrap: "wrap",
  justifyContent: "center",
  alignContent: "flex-start",
  gap: 24,
  padding: "16px 30px 60px",
};

const estiloCuadro = {
  width: 160,
  height: 160,
  background: "var(--blanco)",
  borderRadius: "var(--radio-seccion)",
  boxShadow: "var(--sombra-panel)",
  display: "flex",
  flexDirection: "column",
  alignItems: "center",
  justifyContent: "center",
  gap: 10,
  textAlign: "center",
  textDecoration: "none",
  color: "inherit",
  padding: 12,
  transition: "transform 0.15s ease, box-shadow 0.15s ease",
};

/**
 * Lista de señas de un módulo: cada seña se muestra como un cuadro
 * independiente. Al elegir una, se entra a su práctica individual.
 */
export default function VistaModulo() {
  const { moduloId } = useParams();
  const navigate = useNavigate();
  const { estado, error, obtenerModulo } = useCatalogo();
  const modulo = obtenerModulo(moduloId);

  if (estado === "cargando") {
    return (
      <div className="layout-pantalla-completa">
        <Upbar titulo="Módulo" volverA="/practica" />
        <div style={estiloFinal}>
          <p>Cargando módulo…</p>
        </div>
      </div>
    );
  }

  if (estado === "error") {
    return (
      <div className="layout-pantalla-completa">
        <Upbar titulo="Módulo" volverA="/practica" />
        <div style={estiloFinal}>
          <p>No se pudo cargar el catálogo: {error}</p>
          <button type="button" className="boton-primario" onClick={() => navigate("/practica")}>
            Volver al menú principal
          </button>
        </div>
      </div>
    );
  }

  if (!modulo) {
    return (
      <div className="layout-pantalla-completa">
        <Upbar titulo="Módulo no encontrado" volverA="/practica" />
        <div style={estiloFinal}>
          <p>No existe el módulo «{moduloId}».</p>
          <button type="button" className="boton-primario" onClick={() => navigate("/practica")}>
            Volver al menú principal
          </button>
        </div>
      </div>
    );
  }

  if (!modulo.disponible) {
    return (
      <div className="layout-pantalla-completa">
        <Upbar titulo={`Módulo · ${modulo.titulo}`} volverA="/practica" />
        <div style={estiloFinal}>
          <p>Este módulo todavía no está disponible para practicar.</p>
          <button type="button" className="boton-primario" onClick={() => navigate("/practica")}>
            Volver al menú principal
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="layout-pantalla-completa">
      <Upbar titulo={`Módulo · ${modulo.titulo}`} volverA="/practica" />

      <section style={estiloIntro}>
        <p style={{ color: "var(--gris-texto)", margin: 0 }}>
          Elige una seña para practicarla frente a tu cámara.
        </p>
      </section>

      <div style={estiloGrid}>
        {modulo.senas.map((sena) => (
          <Link
            key={sena.id}
            to={`/modulo/${modulo.id}/${sena.id}`}
            style={estiloCuadro}
            onMouseEnter={(e) => {
              e.currentTarget.style.transform = "translateY(-4px)";
              e.currentTarget.style.boxShadow = "0 14px 22px rgba(129,75,252,0.25)";
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.transform = "translateY(0)";
              e.currentTarget.style.boxShadow = "var(--sombra-panel)";
            }}
          >
            <h2 style={{ margin: 0, color: "var(--azul-profundo)", fontSize: "1.1rem" }}>
              {sena.nombre}
            </h2>
          </Link>
        ))}
      </div>
    </div>
  );
}
