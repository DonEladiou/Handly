// Cliente del WebSocket /ws de ml/dinamico/servidor.py (MVP temporal).
// Mismo protocolo de bucle cerrado: se envía un frame y se espera la respuesta
// antes del siguiente. El scoring lo hace SignRecorder en Python (seq_len=50,
// tolerancia=2.5). Objetivo: migrar este scoring a frontend/src/deteccion/.

const ANCHO_FRAME = 640;
const ALTO_FRAME = 480;
const CALIDAD_JPEG = 0.85;

let lienzo = null;
let lienzoCtx = null;

/**
 * Captura el frame ACTUAL del <video> de react-webcam sin aplicar el espejado
 * CSS de la vista previa — replica `ctx.drawImage(video, 0, 0, ...)` de
 * la vista previa CSS, para que el frame que recibe servidor.py sea el mismo
 * (sin flip) que ve practicar.py / cv2.VideoCapture.
 */
function capturarFrame(videoEl) {
  if (!videoEl || videoEl.readyState < 2) return null;

  if (!lienzo) {
    lienzo = document.createElement("canvas");
    lienzo.width = ANCHO_FRAME;
    lienzo.height = ALTO_FRAME;
    lienzoCtx = lienzo.getContext("2d");
  }

  lienzoCtx.drawImage(videoEl, 0, 0, ANCHO_FRAME, ALTO_FRAME);
  return lienzo.toDataURL("image/jpeg", CALIDAD_JPEG);
}

function urlWebSocket() {
  const protocolo = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${protocolo}//${window.location.host}/ws`;
}

/**
 * Crea una conexión persistente al WebSocket de servidor.py para la práctica
 * de UNA seña dinámica. `iniciarGrabacion` dispara el bucle cerrado de envío
 * de frames hasta que el servidor reporta `recording: false` (grabación
 * evaluada) o se llama a `cerrar()`.
 */
export function crearConexionPractica() {
  let ws = null;
  let activo = false;

  function conectar() {
    return new Promise((resolve, reject) => {
      const socket = new WebSocket(urlWebSocket());
      socket.onopen = () => resolve(socket);
      socket.onerror = () => reject(new Error("No se pudo conectar con servidor.py"));
      ws = socket;
    });
  }

  async function iniciarGrabacion(signId, videoRef, { onProgreso, onResultado, onError }) {
    activo = true;

    try {
      if (!ws || ws.readyState !== WebSocket.OPEN) {
        ws = await conectar();
      }
    } catch {
      activo = false;
      onError?.();
      return;
    }

    function enviarFrame(start) {
      const videoEl = videoRef.current?.video;
      const frame = capturarFrame(videoEl);
      if (!frame) {
        if (activo) requestAnimationFrame(() => enviarFrame(start));
        return;
      }
      ws.send(JSON.stringify({ sign: signId, frame, start }));
    }

    ws.onmessage = (evento) => {
      if (!activo) return;
      let datos;
      try {
        datos = JSON.parse(evento.data);
      } catch {
        return;
      }

      const { score, recording, progress, message } = datos;
      if (recording) {
        onProgreso?.((progress ?? 0) / 100);
        enviarFrame(false);
      } else {
        activo = false;
        onResultado?.(score ?? null, message ?? "");
      }
    };

    ws.onclose = () => {
      if (!activo) return;
      activo = false;
      onError?.();
    };

    ws.onerror = () => {
      if (!activo) return;
      activo = false;
      onError?.();
    };

    enviarFrame(true);
  }

  function cerrar() {
    activo = false;
    ws?.close();
    ws = null;
  }

  return { iniciarGrabacion, cerrar };
}
