import { Routes, Route, Navigate } from "react-router-dom";
import VistaMenu from "./views/VistaMenu";
import VistaModulo from "./views/VistaModulo";
import VistaSena from "./views/VistaSena";
import VistaLogin from "./views/VistaLogin";
import ProtectedRoute from "./components/ProtectedRoute";

function App() {
  return (
    <Routes>
      {/* Ruta Pública */}
      <Route path="/login" element={<VistaLogin />} />
      
      {/* Rutas Protegidas */}
      <Route path="/" element={<ProtectedRoute><VistaMenu /></ProtectedRoute>} />
      <Route path="/modulo/:moduloId" element={<ProtectedRoute><VistaModulo /></ProtectedRoute>} />
      <Route path="/modulo/:moduloId/:senaId" element={<ProtectedRoute><VistaSena /></ProtectedRoute>} />
      
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;
