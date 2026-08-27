import { HelpCircle } from "react-feather";
/**
 * Pantalla de inicio: solo el contenido del home.
 * El Sidebar lo pone LayoutApp; esta vista no lo incluye.
 */
export default function VistaInicio() {
  return (
    <div className="home">
      <header>
        <h1>Hola, usuario!</h1>
        <h2>Bienvenido a Handly, la plataforma de aprendizaje de señas</h2>
      </header>

      <div className="home-grid">
        <section className="home-col-left">
          <article className="last-module-card">
            <p>Continuar aprendiendo</p>
            <h3>Modulo Vocales (static)</h3>
          </article>
          <article className="pending-module-card">
            <h3>Actividades pendientes</h3>
          </article>

        </section>

        <aside className="home-col-right">
          <section className="superior-cards">
            <article className="streak-card">
              <span className="emoji">🔥</span>
              <h3>7 días</h3>
              <p>Racha actual</p>
            </article>
            <article className="last-bag-card">
            <span className="emoji">🎉</span>
              <h3>Logro epico</h3>
              <p>Ultimo logro</p>
            </article>
          </section>
          <article className="DYK-card">
            <h3><HelpCircle size={24} />   ¿Sabías que...?</h3>
            <p>Lorem, ipsum dolor sit amet consectetur adipisicing elit. Tenetur ipsum reprehenderit saepe quo suscipit rerum sequi corporis, asperiores error eveniet possimus. Minus, nulla laboriosam corrupti nemo, veritatis, perferendis libero magnam at soluta in culpa ex?</p>
          </article>
        </aside>
      </div>
    </div>
  );
}
