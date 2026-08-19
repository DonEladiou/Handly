import { Routes, Route, Navigate } from "react-router-dom";
import VistaMenu from "./views/VistaMenu";
import VistaModulo from "./views/VistaModulo";
import VistaSena from "./views/VistaSena";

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
