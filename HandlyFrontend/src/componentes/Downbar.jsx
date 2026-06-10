const estiloBarra = {
  flexShrink: 0,
  display: "flex",
  justifyContent: "center",
  padding: "18px 0 28px",
};

/**
 * Barra inferior con un único botón de acción central, estilo "pill" púrpura
 * con hover invertido — mismo patrón visual que Handly-front-PMV/Downbar.
 */
export default function Downbar({ texto, onClick, disabled = false }) {
  return (
    <footer style={estiloBarra}>
      <button type="button" className="boton-primario" onClick={onClick} disabled={disabled}>
        {texto}
      </button>
    </footer>
  );
}
