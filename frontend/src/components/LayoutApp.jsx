import { Outlet } from "react-router-dom";
import Sidebar from "./Sidebar";

/**
 * Layout compartido: Sidebar fijo + zona de contenido.
 *
 * <Outlet /> es el "hueco" de React Router. Ahí se renderiza la ruta hija
 * (VistaMenu, VistaModulo, etc.) sin desmontar el Sidebar.
 */
export default function LayoutApp() {
  return (
    <div className="layout-app">
      <Sidebar />
      <main className="layout-contenido">
        <Outlet />
      </main>
    </div>
  );
}
