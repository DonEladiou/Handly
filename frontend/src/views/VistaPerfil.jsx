import { useAuth } from "../context/AuthContext";

export default function VistaPerfil() {
  const { user } = useAuth();

  return (
    <main className="max-w-[1200px] mx-auto p-md md:p-lg space-y-lg md:space-y-xl">
      {/* Page Header */}
      <div className="flex items-center justify-between mt-md">
        <h2 className="font-headline-lg-mobile md:font-headline-lg text-headline-lg-mobile md:text-headline-lg text-on-background">Mi Perfil</h2>
        <button className="bg-surface-container w-10 h-10 rounded-full flex items-center justify-center hover-lift border border-outline-variant text-primary shadow-soft">
          <span className="material-symbols-outlined">settings</span>
        </button>
      </div>

      {/* Bento Grid Layout */}
      <div className="grid grid-cols-1 md:grid-cols-12 gap-lg">
        {/* User Identification Card */}
        <div className="md:col-span-4 bg-surface rounded-lg p-lg border border-outline-variant shadow-floating hover-lift relative overflow-hidden group">
          <div className="absolute -top-10 -right-10 w-32 h-32 bg-primary-container rounded-full blur-3xl opacity-30 group-hover:opacity-50 transition-opacity"></div>
          <div className="flex flex-col items-center text-center space-y-md relative z-10">
            <div className="w-24 h-24 rounded-full bg-gradient-to-tr from-primary to-secondary-container p-1 shadow-floating">
              <img className="w-full h-full object-cover rounded-full bg-surface" src="https://lh3.googleusercontent.com/aida-public/AB6AXuB2g-oyNHEM9DWSsDe3JPYQNLdwHvh1FyR5oTyATeZQb5WtOH7tJ09Vg9uM97xDml2Iykyoh8NG06Px-o8sGF03-QYAhtT5smyDvaUPs7ySr7i4JQvq21X-1m7ZvXys54RIpndnep5w7St7WpiYoUb4TK-F1SAGEESGRc524DOxEDeyoDCWFDsYebaZ1Y1OAaX_LJ2H8kUHL4p244JpZyICMiIXczp7Mkerj7BGLw1_xzGzAjdJqzC6" alt="Avatar" />
            </div>
            <div>
              <h3 className="font-headline-md text-headline-md text-on-surface">
                {user?.user_metadata?.username || user?.email || "Usuario"}
              </h3>
              <div className="inline-flex items-center gap-xs mt-sm px-md py-xs bg-primary-fixed rounded-full text-on-primary-fixed font-button text-button border border-primary-fixed-dim">
                <span className="material-symbols-outlined text-[18px]">verified</span>
                <span>Nivel 4</span>
              </div>
            </div>
          </div>
        </div>

        {/* Stats Summary */}
        <div className="md:col-span-8 grid grid-cols-1 sm:grid-cols-3 gap-md">
          {/* Streak Card */}
          <div className="bg-surface rounded-lg p-md border border-outline-variant shadow-soft flex flex-col justify-center items-center hover-lift relative overflow-hidden">
            <div className="w-12 h-12 bg-surface-container-high rounded-full flex items-center justify-center mb-sm">
              <span className="text-[24px]">🔥</span>
            </div>
            <span className="font-label-caps text-label-caps text-on-surface-variant uppercase">Racha Actual</span>
            <span className="font-display text-display text-streak-fire mt-xs">
              {user?.profile?.streak || 0} días
            </span>
          </div>

          {/* Points Card */}
          <div className="bg-surface rounded-lg p-md border border-outline-variant shadow-soft flex flex-col justify-center items-center hover-lift relative overflow-hidden">
            <div className="w-12 h-12 bg-surface-container-high rounded-full flex items-center justify-center mb-sm">
              <span className="text-[24px]">⭐</span>
            </div>
            <span className="font-label-caps text-label-caps text-on-surface-variant uppercase">Puntos Totales</span>
            <span className="font-display text-display text-primary mt-xs">
              {user?.profile?.total_points || 0}
            </span>
          </div>

          {/* Badges Card */}
          <div className="bg-surface rounded-lg p-md border border-outline-variant shadow-soft flex flex-col justify-center items-center hover-lift relative overflow-hidden">
            <div className="w-12 h-12 bg-surface-container-high rounded-full flex items-center justify-center mb-sm">
              <span className="text-[24px]">🏅</span>
            </div>
            <span className="font-label-caps text-label-caps text-on-surface-variant uppercase">Insignias</span>
            <span className="font-display text-display text-secondary-container mt-xs">5</span>
          </div>
        </div>

        {/* Performance Section */}
        <div className="md:col-span-12 space-y-md">
          <h3 className="font-headline-md text-headline-md text-on-background flex items-center gap-sm">
            <span className="material-symbols-outlined text-primary">monitoring</span>
            Mi Desempeño
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-lg">
            <div className="bg-surface rounded-lg p-lg border border-outline-variant shadow-soft relative">
              <h4 className="font-body-lg text-body-lg text-on-surface-variant mb-md">Precisión promedio</h4>
              <div className="flex items-end justify-between">
                <span className="font-display text-display text-success-teal">86%</span>
                <span className="material-symbols-outlined text-success-teal text-[40px] opacity-20 absolute right-lg top-lg">trending_up</span>
              </div>
              <div className="w-full bg-surface-container h-3 rounded-full mt-lg overflow-hidden">
                <div className="bg-gradient-to-r from-tertiary-fixed to-tertiary-container h-full rounded-full w-[86%]"></div>
              </div>
              <p className="font-label-caps text-label-caps text-on-surface-variant mt-sm text-right">+2% esta semana</p>
            </div>

            <div className="bg-surface rounded-lg p-lg border border-outline-variant shadow-soft relative">
              <h4 className="font-body-lg text-body-lg text-on-surface-variant mb-md">Tiempo de práctica</h4>
              <div className="flex items-end justify-between">
                <div className="flex items-baseline gap-xs">
                  <span className="font-display text-display text-secondary">3</span>
                  <span className="font-body-lg text-body-lg text-on-surface-variant">h</span>
                  <span className="font-display text-display text-secondary ml-xs">42</span>
                  <span className="font-body-lg text-body-lg text-on-surface-variant">m</span>
                </div>
                <span className="material-symbols-outlined text-secondary text-[40px] opacity-20 absolute right-lg top-lg">schedule</span>
              </div>
              <div className="w-full bg-surface-container h-3 rounded-full mt-lg overflow-hidden flex gap-xs">
                <div className="bg-secondary w-1/4 h-full rounded-l-full"></div>
                <div className="bg-secondary/70 w-[20%] h-full"></div>
                <div class="bg-secondary/40 w-[15%] h-full"></div>
              </div>
            </div>
          </div>
        </div>

        {/* Areas for Improvement */}
        <div className="md:col-span-6 bg-surface rounded-lg p-lg border border-outline-variant shadow-soft">
          <div className="flex items-center justify-between mb-lg">
            <h3 className="font-headline-md text-headline-md text-on-background flex items-center gap-sm">
              <span className="material-symbols-outlined text-error">flag</span>
              Puntos a mejorar
            </h3>
          </div>
          <div className="space-y-md">
            <div className="flex items-center justify-between p-md bg-surface-container-low rounded-lg border border-outline-variant hover-lift">
              <div className="flex items-center gap-md">
                <div className="w-12 h-12 bg-white rounded-full flex items-center justify-center border border-outline-variant text-headline-md font-display font-bold text-on-surface">R</div>
                <div>
                  <h4 className="font-button text-button text-on-surface">Letra R</h4>
                  <p className="font-body-md text-body-md text-error flex items-center gap-xs text-sm">
                    <span className="material-symbols-outlined text-[16px]">error</span>
                    8 fallos recientes
                  </p>
                </div>
              </div>
              <button className="bg-white border-2 border-secondary text-secondary font-button text-button px-md py-sm rounded-full hover:bg-secondary-fixed transition-colors">
                Practicar
              </button>
            </div>
          </div>
        </div>

        {/* Badges Grid */}
        <div className="md:col-span-6 bg-surface rounded-lg p-lg border border-outline-variant shadow-soft">
          <div className="flex items-center justify-between mb-lg">
            <h3 className="font-headline-md text-headline-md text-on-background flex items-center gap-sm">
              <span className="material-symbols-outlined text-primary-container">workspace_premium</span>
              Mis insignias
            </h3>
            <button className="text-primary font-button text-button hover:underline">Ver todas</button>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-md">
            <div className="flex flex-col items-center text-center p-sm hover-lift cursor-pointer">
              <div className="w-16 h-16 bg-gradient-to-br from-primary-fixed to-primary-container rounded-full p-xs mb-sm shadow-soft relative group">
                <div className="w-full h-full bg-white rounded-full flex items-center justify-center border-2 border-primary-container">
                  <span className="text-[32px]">🅰️</span>
                </div>
                <div className="absolute -bottom-2 -right-2 bg-primary text-white w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold border-2 border-white">3</div>
              </div>
              <span className="font-button text-button text-on-surface text-sm">Vocales</span>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
