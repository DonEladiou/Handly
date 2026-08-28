import { useState } from "react";
import { useAuth } from "../context/AuthContext";

export default function VistaTienda() {
  const { user } = useAuth();
  const [modalOpen, setModalOpen] = useState(false);

  // Ejemplo de estado para manejar la animación del modal
  const [modalScale, setModalScale] = useState("scale-95 opacity-0");

  const openModal = () => {
    setModalOpen(true);
    setTimeout(() => {
      setModalScale("scale-100 opacity-100");
    }, 10);
  };

  const closeModal = () => {
    setModalScale("scale-95 opacity-0");
    setTimeout(() => {
      setModalOpen(false);
    }, 200);
  };

  const confirmUnlock = (e) => {
    const btn = e.currentTarget;
    const originalText = btn.innerText;
    btn.innerHTML = '<span class="material-symbols-outlined animate-spin text-sm">progress_activity</span> Procesando...';

    setTimeout(() => {
      btn.innerText = '¡Desbloqueado!';
      btn.classList.add('bg-success-teal');
      btn.classList.remove('from-primary', 'to-primary-container');
      setTimeout(() => {
        closeModal();
        setTimeout(() => {
          btn.innerText = originalText;
          btn.classList.remove('bg-success-teal');
          btn.classList.add('from-primary', 'to-primary-container');
        }, 300);
      }, 800);
    }, 600);
  };

  return (
    <div className="flex-1 p-md md:p-lg pb-[100px] md:pb-lg max-w-container-max mx-auto w-full flex flex-col md:flex-row gap-lg dot-matrix">
      {/* Left Column: Shop Catalog */}
      <div className="w-full md:w-8/12 flex flex-col gap-lg">
        {/* Shop Header */}
        <div className="glass-panel p-lg rounded-xl shadow-soft border border-outline-variant relative overflow-hidden">
          <div className="absolute -right-10 -top-10 w-32 h-32 bg-primary-container opacity-20 rounded-full blur-2xl"></div>
          <div className="relative z-10 flex flex-col md:flex-row justify-between items-start md:items-center gap-md">
            <div>
              <h1 className="font-display text-headline-lg font-headline-lg text-on-surface flex items-center gap-sm">
                <span className="text-streak-fire">⭐</span> {user?.profile?.total_points || 0} puntos
              </h1>
              <p className="font-body-md text-body-md text-on-surface-variant mt-sm max-w-md">
                Usa los puntos que ganas practicando para personalizar Handly.
              </p>
            </div>
          </div>
        </div>

        {/* Filters */}
        <div className="flex flex-wrap gap-sm">
          <button className="px-md py-sm rounded-full font-label-caps text-label-caps font-bold bg-primary text-on-primary shadow-soft hover-lift">Todos</button>
          <button className="px-md py-sm rounded-full font-label-caps text-label-caps font-bold bg-surface-container-lowest text-on-surface-variant border border-outline-variant hover:bg-surface-container-low transition-colors hover-lift">Fondos</button>
          <button className="px-md py-sm rounded-full font-label-caps text-label-caps font-bold bg-surface-container-lowest text-on-surface-variant border border-outline-variant hover:bg-surface-container-low transition-colors hover-lift">Marcos</button>
          <button className="px-md py-sm rounded-full font-label-caps text-label-caps font-bold bg-surface-container-lowest text-on-surface-variant border border-outline-variant hover:bg-surface-container-low transition-colors hover-lift">Avatares</button>
        </div>

        {/* Product Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-2 xl:grid-cols-3 gap-md">
          {/* Card 1 */}
          <div className="bg-surface-container-lowest rounded-DEFAULT border border-outline-variant shadow-soft overflow-hidden flex flex-col hover-lift">
            <div className="h-32 bg-gradient-to-br from-indigo-900 to-purple-900 flex items-center justify-center relative group cursor-pointer" onClick={openModal}>
              <span className="text-4xl">🌌</span>
              <div className="absolute inset-0 bg-on-surface/10 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                <span className="material-symbols-outlined text-white text-3xl">zoom_in</span>
              </div>
            </div>
            <div className="p-md flex flex-col flex-1">
              <h3 className="font-display text-headline-md font-headline-md text-on-surface mb-xs">Fondo Galaxia</h3>
              <div className="flex items-center gap-xs text-primary font-bold mb-md">
                <span className="material-symbols-outlined text-sm">stars</span> 300 pts
              </div>
              <button className="mt-auto w-full py-sm px-md rounded-full font-button text-button bg-gradient-to-r from-primary to-primary-container text-on-primary shadow-soft hover:opacity-90 transition-opacity" onClick={openModal}>
                Desbloquear
              </button>
            </div>
          </div>

          {/* Locked Card */}
          <div className="bg-surface-container-low rounded-DEFAULT border border-outline-variant shadow-soft overflow-hidden flex flex-col opacity-75">
            <div className="h-32 bg-surface-variant flex items-center justify-center relative grayscale">
              <span className="text-4xl">👑</span>
              <div className="absolute inset-0 bg-on-surface/5 flex items-center justify-center">
                <span className="material-symbols-outlined text-on-surface-variant text-4xl">lock</span>
              </div>
            </div>
            <div className="p-md flex flex-col flex-1">
              <h3 className="font-display text-headline-md font-headline-md text-on-surface mb-xs text-on-surface-variant">Corona Dorada</h3>
              <div className="flex items-center gap-xs text-on-surface-variant font-bold mb-xs">
                <span className="material-symbols-outlined text-sm">stars</span> 500 pts
              </div>
              <div className="text-xs text-error font-medium mb-md">Te faltan 140 puntos</div>
              <button className="mt-auto w-full py-sm px-md rounded-full font-button text-button bg-surface-variant text-on-surface-variant cursor-not-allowed">
                Bloqueado
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Right Column: Preview Sidebar */}
      <div className="w-full md:w-4/12 flex flex-col">
        <div className="sticky top-[100px] bg-surface-container-lowest rounded-xl shadow-floating border-t-4 border-t-primary border-l border-r border-b border-outline-variant overflow-hidden">
          <div className="p-md bg-gradient-to-b from-primary-container/20 to-transparent">
            <h2 className="font-display text-headline-md font-headline-md text-on-surface mb-sm">Tu estilo</h2>
            <div className="relative w-full aspect-square rounded-lg overflow-hidden mb-md shadow-inner bg-surface-variant flex items-center justify-center border-4 border-primary">
              <div className="absolute inset-0 bg-gradient-to-br from-indigo-100 to-purple-100 z-0"></div>
              <div className="relative z-10 w-3/4 h-3/4 bg-surface-container-lowest rounded-full shadow-soft flex items-center justify-center">
                <img className="w-full h-full object-cover rounded-full" src="https://lh3.googleusercontent.com/aida-public/AB6AXuCBYDCKvBhmlWzqTX0M0H0NWxs1TRjSF2NC1RlTjbtY2kleDLHlayQG06ZUyK4w3VLyosgYbm_sP1qizSrd06BseDqTEUfvKd3GZm_SrecPA5PZRasZGK3UTF7Tn5aMC7Ux-Ic9Gg7L53q0mQsMZ6uMLh2mWVxOta1wLP-8mgSpz6oE3_KZHqJ761Gzm8Nz41oDSrhjeOxk-EJ3yUl1jFveHAAbmAiRFZieLC_V3BGXMp-HDXr8FVQg" alt="Avatar" />
              </div>
              <div className="absolute bottom-sm right-sm bg-surface-container-lowest px-sm py-xs rounded-full border border-outline-variant shadow-soft flex items-center gap-xs z-20">
                <span className="w-2 h-2 rounded-full bg-success-teal"></span>
                <span className="text-xs font-bold text-on-surface-variant">Equipado</span>
              </div>
            </div>

            <div className="mb-md">
              <div className="flex justify-between items-center mb-xs">
                <span className="font-label-caps text-label-caps text-on-surface-variant">Nivel 12</span>
                <span className="font-label-caps text-label-caps text-on-surface-variant">
                  {user?.profile?.total_points || 0} / 2.000 pts
                </span>
              </div>
              <div className="w-full h-3 bg-surface-container rounded-full overflow-hidden">
                <div className="h-full bg-gradient-to-r from-tertiary-fixed to-tertiary-container rounded-full w-[62%]"></div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Modal Overlay */}
      {modalOpen && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center">
          <div className="absolute inset-0 bg-on-background/40 backdrop-blur-sm" onClick={closeModal}></div>
          <div className={`relative bg-surface-container-lowest w-[90%] max-w-md rounded-xl shadow-floating border border-outline-variant p-lg transform transition-all duration-200 ${modalScale}`}>
            <div className="flex justify-between items-start mb-md">
              <h3 className="font-display text-headline-md font-headline-md text-on-surface">¿Desbloquear este elemento?</h3>
              <button className="text-on-surface-variant hover:text-on-surface bg-surface-container-low rounded-full p-xs" onClick={closeModal}>
                <span className="material-symbols-outlined">close</span>
              </button>
            </div>
            <div className="flex flex-col items-center justify-center p-md bg-surface-container rounded-lg border-2 border-indigo-300 border-dashed mb-md">
              <span className="text-6xl mb-sm">✨</span>
              <p className="font-bold text-on-surface">Marco Constelación</p>
            </div>
            <div className="space-y-sm mb-lg">
              <div className="flex justify-between items-center py-xs border-b border-outline-variant/50">
                <span className="text-on-surface-variant">Saldo actual:</span>
                <span className="font-bold text-on-surface flex items-center gap-xs"><span className="text-streak-fire">⭐</span> {user?.profile?.total_points || 0} pts</span>
              </div>
              <div className="flex justify-between items-center py-xs border-b border-outline-variant/50">
                <span className="text-on-surface-variant">Costo:</span>
                <span className="font-bold text-error flex items-center gap-xs">- 450 pts</span>
              </div>
              <div className="flex justify-between items-center py-xs pt-sm">
                <span className="font-bold text-on-surface">Saldo después:</span>
                <span className="font-bold text-success-teal flex items-center gap-xs"><span className="text-streak-fire">⭐</span> {Math.max(0, (user?.profile?.total_points || 0) - 450)} pts</span>
              </div>
            </div>
            <div className="flex gap-md w-full">
              <button className="flex-1 py-sm px-md rounded-full font-button text-button bg-surface-container-lowest text-on-surface-variant border border-outline-variant hover:bg-surface-container-low transition-colors" onClick={closeModal}>
                Cancelar
              </button>
              <button className="flex-1 py-sm px-md rounded-full font-button text-button bg-gradient-to-r from-primary to-primary-container text-on-primary shadow-soft hover:opacity-90 transition-opacity" onClick={confirmUnlock}>
                Confirmar
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
