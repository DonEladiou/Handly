import { Routes, Route, Navigate } from "react-router-dom";
import LayoutApp from "./components/LayoutApp";
import VistaInicio from "./views/VistaInicio";
import VistaMenu from "./views/VistaMenu";
import VistaModulo from "./views/VistaModulo";
import VistaSena from "./views/VistaSena";

/**
 * Rutas anidadas:
 * - Dentro de LayoutApp → Sidebar visible
 * - VistaSena (práctica de una seña) → fuera, pantalla completa
 */
function App() {
  return (
    <Routes>
      <Route element={<LayoutApp />}>
        <Route path="/" element={<VistaInicio />} />
        <Route path="/practica" element={<VistaMenu />} />
        <Route path="/modulo/:moduloId" element={<VistaModulo />} />
      </Route>

      <Route path="/modulo/:moduloId/:senaId" element={<VistaSena />} />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;
