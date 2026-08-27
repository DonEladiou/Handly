import { NavLink } from "react-router-dom";
import { Home, BookOpen, Users, ShoppingCart, User } from "react-feather";
/* Iconos de https://feathericons.com */


export default function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">Handly</div>
      <nav className="sidebar-nav">
        <NavLink to="/" end>
          <Home size={18} />
          Inicio
        </NavLink>
        <NavLink to="/practica">
          <BookOpen size={18} />
          Práctica
        </NavLink>
        <NavLink to="/grupos">
          <Users size={18} />
          Grupos
        </NavLink>
        <NavLink to="/tienda">
          <ShoppingCart size={18} />
          Tienda
        </NavLink>
        <NavLink to="/perfil">
          <User size={18} />
          Perfil
        </NavLink>
      </nav>
    </aside>
  );
}
