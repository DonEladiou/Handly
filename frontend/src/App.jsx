import { Routes, Route, Navigate } from "react-router-dom";
import LayoutApp from "./components/LayoutApp";
import VistaInicio from "./views/VistaInicio";
import VistaMenu from "./views/VistaMenu";
import VistaModulo from "./views/VistaModulo";
import VistaSena from "./views/VistaSena";
import VistaLogin from "./views/VistaLogin";
import ProtectedRoute from "./components/ProtectedRoute";

/**
 * Rutas anidadas:
 * - Dentro de LayoutApp → Sidebar visible
 * - VistaSena (práctica de una seña) → fuera, pantalla completa
 */
function App() {
  return (
    <Routes>
      {/* Ruta Pública */}
      <Route path="/login" element={<VistaLogin />} />
      
      {/* Rutas Protegidas con Sidebar (LayoutApp) */}
      <Route element={<ProtectedRoute><LayoutApp /></ProtectedRoute>}>
        <Route path="/" element={<VistaInicio />} />
        <Route path="/practica" element={<VistaMenu />} />
        <Route path="/modulo/:moduloId" element={<VistaModulo />} />
      </Route>

      {/* Rutas Protegidas sin Sidebar (Pantalla completa) */}
      <Route path="/modulo/:moduloId/:senaId" element={<ProtectedRoute><VistaSena /></ProtectedRoute>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;
