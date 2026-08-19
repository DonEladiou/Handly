import { useEffect, useState } from "react";
import { obtenerModulos } from "../services/catalogo";

/**
 * Carga el catálogo de módulos/lecciones desde Supabase una vez
 * (el servicio cachea el resultado en memoria).
 */
export function useCatalogo() {
  const [modulos, setModulos] = useState([]);
  const [estado, setEstado] = useState("cargando");
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelado = false;

    obtenerModulos()
      .then((data) => {
        if (cancelado) return;
        setModulos(data);
        setEstado("listo");
      })
      .catch((err) => {
        if (cancelado) return;
        setError(err.message ?? "No se pudo cargar el catálogo");
        setEstado("error");
      });

    return () => {
      cancelado = true;
    };
  }, []);

  function obtenerModulo(slug) {
    return modulos.find((m) => m.id === slug) ?? null;
  }

  return { modulos, estado, error, obtenerModulo };
}
