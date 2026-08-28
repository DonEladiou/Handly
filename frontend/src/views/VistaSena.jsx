import { useNavigate, useParams } from "react-router-dom";
import Upbar from "../components/Upbar";
import VistaPractica from "./VistaPractica";
import { useCatalogo } from "../hooks/useCatalogo";
import { useAuth } from "../context/AuthContext";
import { guardarProgreso } from "../services/progreso";
import { useState } from "react";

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

export default function VistaSena() {
  const { moduloId, senaId } = useParams();
  const navigate = useNavigate();
  const { estado, error, obtenerModulo } = useCatalogo();
  const { user, refreshProfile } = useAuth();

  const modulo = obtenerModulo(moduloId);
  const sena = modulo?.senas.find((s) => s.id === senaId);
  const [puntosGanados, setPuntosGanados] = useState(false);

  if (estado === "cargando") {
    return (
      <div className="layout-pantalla-completa">
        <Upbar titulo="Seña" />
        <div style={estiloFinal}>
          <p>Cargando seña…</p>
        </div>
      </div>
    );
  }

  if (estado === "error") {
    return (
      <div className="layout-pantalla-completa">
        <Upbar titulo="Seña" />
        <div style={estiloFinal}>
          <p>No se pudo cargar el catálogo: {error}</p>
          <button type="button" className="boton-primario" onClick={() => navigate("/practica")}>
            Volver al menú principal
          </button>
        </div>
      </div>
    );
  }

  if (!modulo || !modulo.disponible || !sena) {
    return (
      <div className="layout-pantalla-completa">
        <Upbar titulo="Seña no encontrada" />
        <div style={estiloFinal}>
          <p>No existe la seña «{senaId}».</p>
          <button type="button" className="boton-primario" onClick={() => navigate("/practica")}>
            Volver al menú principal
          </button>
        </div>
      </div>
    );
  }

  const volverA = `/modulo/${modulo.id}`;

  const handleAprobado = async (scoreMatch) => {
    if (!puntosGanados && user) {
      setPuntosGanados(true);
      await guardarProgreso(user.id, sena.db_id, scoreMatch, sena.puntos);
      await refreshProfile(); // Refresca los puntos en el header/tienda
    }
  };

  return (
    <div className="layout-pantalla-completa">
      <Upbar titulo={`${modulo.titulo} · ${sena.nombre}`} volverA={volverA} />
      <VistaPractica
        key={sena.id}
        sena={sena}
        onVolver={() => navigate(volverA)}
        onAprobado={handleAprobado}
      />
    </div>
  );
}
