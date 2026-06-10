import { useNavigate, useParams } from "react-router-dom";
import Upbar from "../componentes/Upbar";
import VistaPractica from "./VistaPractica";
import { obtenerModulo } from "../data/modulos";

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

/**
 * Práctica de UNA seña elegida desde el grid del módulo. La barra superior
 * vuelve al listado de señas del módulo, y la práctica se cierra con un
 * botón "Volver" (sin flujo de avance secuencial).
 */
export default function VistaSena() {
  const { moduloId, senaId } = useParams();
  const navigate = useNavigate();
  const modulo = obtenerModulo(moduloId);
  const sena = modulo?.senas.find((s) => s.id === senaId);

  if (!modulo || !modulo.disponible || !sena) {
    return (
      <div className="layout-pantalla-completa">
        <Upbar titulo="Seña no encontrada" />
        <div style={estiloFinal}>
          <p>No existe la seña «{senaId}».</p>
          <button type="button" className="boton-primario" onClick={() => navigate("/")}>
            Volver al menú principal
          </button>
        </div>
      </div>
    );
  }

  const volverA = `/modulo/${modulo.id}`;

  return (
    <div className="layout-pantalla-completa">
      <Upbar titulo={`${modulo.titulo} · ${sena.nombre}`} volverA={volverA} />
      <VistaPractica key={sena.id} sena={sena} onVolver={() => navigate(volverA)} />
    </div>
  );
}
