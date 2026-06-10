import { Routes, Route, Navigate } from "react-router-dom";
import VistaMenu from "./vistas/VistaMenu";
import VistaModulo from "./vistas/VistaModulo";
import VistaSena from "./vistas/VistaSena";

function App() {
  return (
    <Routes>
      <Route path="/" element={<VistaMenu />} />
      <Route path="/modulo/:moduloId" element={<VistaModulo />} />
      <Route path="/modulo/:moduloId/:senaId" element={<VistaSena />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;
