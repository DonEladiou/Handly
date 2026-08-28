import { Routes, Route, Navigate } from "react-router-dom";
import LayoutApp from "./components/LayoutApp";
import VistaInicio from "./views/VistaInicio";
import VistaMenu from "./views/VistaMenu";
import VistaModulo from "./views/VistaModulo";
import VistaSena from "./views/VistaSena";
import VistaLogin from "./views/VistaLogin";
import VistaPerfil from "./views/VistaPerfil";
import VistaTienda from "./views/VistaTienda";
import ProtectedRoute from "./components/ProtectedRoute";


function App() {
  return (
    <Routes>
      <Route path="/login" element={<VistaLogin />} />


      <Route element={<ProtectedRoute><LayoutApp /></ProtectedRoute>}>
        <Route path="/" element={<VistaInicio />} />
        <Route path="/practica" element={<VistaMenu />} />
        <Route path="/modulo/:moduloId" element={<VistaModulo />} />
        <Route path="/perfil" element={<VistaPerfil />} />
        <Route path="/tienda" element={<VistaTienda />} />
      </Route>


      <Route path="/modulo/:moduloId/:senaId" element={<ProtectedRoute><VistaSena /></ProtectedRoute>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;
