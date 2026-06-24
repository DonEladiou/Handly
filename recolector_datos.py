"""
Handly — Recolector de Datos LSCh v5

Punto de entrada único para capturar/grabar señas, sea cual sea su tipo:

  Estáticas   Un frame por muestra con Hard Masking por modalidad.
              Dataset jerárquico: dataset/estatica/{modalidad}/{nombre}/N.npy
              Metadatos en dataset/senas_metadata.json.

  Dinámicas   Graba referencias de 30 frames por seña (pueden ser varias).
              Dataset: dataset/dinamica/manos/{nombre}/N.npy  (multi-referencia)
              Tras agregar referencias, recalibra con:
                python entrenar_modelo.py --tipo dinamica
"""

import cv2
import mediapipe as mp
import numpy as np
import os
import shutil
import json
import time

from handly_utils import (
    extraer_landmarks, aplicar_mascara,
    FACE_LANDMARKS, HAND_LANDMARKS, FEATURE_SIZE, SEQUENCE_LENGTH,
    ruta_sena as _calcular_ruta,
)
from geometria_avanzada import extraer_features_dinamicas, normalizar_secuencia_dinamica

# ─── Constantes ───────────────────────────────────────────────────────────────
NUM_SEQUENCES  = 30
DATASET_DIR    = "dataset"
DATASET_DIN    = os.path.join(DATASET_DIR, "dinamica", "manos")
MAESTRAS_DIR   = "maestras"
METADATA_FILE  = os.path.join(DATASET_DIR, "senas_metadata.json")
CONFIDENCE     = 0.7
SEGUNDOS_CUENTA_REGRESIVA = 3

# ─── MediaPipe ────────────────────────────────────────────────────────────────
mp_hands   = mp.solutions.hands
mp_face    = mp.solutions.face_mesh
mp_drawing = mp.solutions.drawing_utils
mp_styles  = mp.solutions.drawing_styles

_FACE_TESS = mp_drawing.DrawingSpec(color=(60, 160, 80),  thickness=1, circle_radius=0)
_FACE_DOT  = mp_drawing.DrawingSpec(color=(0, 220, 180),  thickness=1, circle_radius=1)
_FACE_CONN = mp_drawing.DrawingSpec(color=(0, 170, 255),  thickness=1, circle_radius=0)

# ─── Etiquetas legibles ───────────────────────────────────────────────────────
TIPO_LABEL = {"estatica": "ESTÁTICA (1 frame)"}
MOD_LABEL  = {"manos": "MANOS (cara en cero)", "rostro": "ROSTRO (manos en cero)", "ambos": "AMBOS"}


# ─── Metadata ────────────────────────────────────────────────────────────────

def cargar_metadata() -> dict:
    if os.path.isfile(METADATA_FILE):
        with open(METADATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}

def guardar_metadata(meta: dict):
    os.makedirs(DATASET_DIR, exist_ok=True)
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


# ─── Helpers de dataset ───────────────────────────────────────────────────────

def _ruta_sena(tipo: str, modalidad: str, nombre: str) -> str:
    """Ruta absoluta a la carpeta de una seña dentro del dataset jerárquico."""
    return _calcular_ruta(DATASET_DIR, tipo, modalidad, nombre)


def _siguiente_indice(ruta_dir: str) -> int:
    """Retorna el siguiente índice disponible en la carpeta dada."""
    if not os.path.isdir(ruta_dir):
        return 0
    indices = [
        int(f[:-4]) for f in os.listdir(ruta_dir)
        if f.endswith(".npy") and f[:-4].isdigit()
    ]
    return max(indices) + 1 if indices else 0


def _ruta_desde_meta(info: dict, nombre: str) -> str:
    """
    Obtiene la ruta de la carpeta de la seña.
    Usa el campo "ruta" si existe (dataset migrado), sino calcula la ruta jerárquica.
    """
    if "ruta" in info:
        return os.path.join(DATASET_DIR, info["ruta"])
    return _ruta_sena(info.get("tipo", "estatica"), info.get("modalidad", "ambos"), nombre)


def _listar_senas(retornar=False):
    meta  = cargar_metadata()
    senas = sorted(meta.keys())

    if not senas:
        print("  (dataset vacío)")
        return [] if retornar else None

    print()
    print("  ┌──────────────────────────────────────────────────────────────────┐")
    print("  │  #   Seña               Tipo      Modalidad   Muestras          │")
    print("  ├──────────────────────────────────────────────────────────────────┤")
    for i, nombre in enumerate(senas, 1):
        info     = meta.get(nombre, {})
        tipo_s   = "EST" if info.get("tipo") == "estatica" else "???"
        mod_s    = {"manos": "MANOS", "rostro": "ROSTRO", "ambos": "AMBOS"}.get(info.get("modalidad", ""), "???")
        ruta_dir = _ruta_desde_meta(info, nombre)
        n        = _siguiente_indice(ruta_dir)
        barra    = "█" * min(n, 15) + "░" * max(0, 15 - n)
        print(f"  │  {i:2}. {nombre:<18}  {tipo_s:<8}  {mod_s:<10}  {barra} {n:3}/30       │")
    print("  └──────────────────────────────────────────────────────────────────┘")

    return senas if retornar else None


# ─── Grabador ─────────────────────────────────────────────────────────────────

class Grabador:
    """
    Gestiona el estado de la sesión de cámara.
    Click izq captura 1 frame enmascarado al instante.
    Click der elimina la última muestra en memoria.
    """

    def __init__(self, nombre: str, tipo: str, modalidad: str):
        self.nombre    = nombre
        self.tipo      = tipo
        self.modalidad = modalidad

        self.secuencias_sesion: list[np.ndarray] = []

        self._ultimo_lm: np.ndarray | None = None
        self._msg_texto = ""
        self._msg_ticks = 0

    def mouse_callback(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            self._capturar_estatica()

        elif event == cv2.EVENT_RBUTTONDOWN:
            if self.secuencias_sesion:
                self.secuencias_sesion.pop()
                self._msg(f"Ultima muestra eliminada  ({len(self.secuencias_sesion)} quedan)")
            else:
                self._msg("No hay muestras que eliminar")

    def _capturar_estatica(self):
        if self._ultimo_lm is None:
            self._msg("Espera un momento, sin frame disponible")
            return
        frame_enmascarado = aplicar_mascara(self._ultimo_lm, self.modalidad)
        self.secuencias_sesion.append(
            np.array([frame_enmascarado], dtype=np.float32)  # shape (1, 1530)
        )
        self._msg(f"Muestra estatica {len(self.secuencias_sesion)} capturada", duracion=30)

    def procesar(self, lm: np.ndarray):
        """Actualiza el último landmark disponible para la próxima captura."""
        self._ultimo_lm = lm

    def guardar(self) -> int:
        """Guarda las muestras en la carpeta jerárquica correcta."""
        if not self.secuencias_sesion:
            return 0
        ruta_dir = _ruta_sena(self.tipo, self.modalidad, self.nombre)
        os.makedirs(ruta_dir, exist_ok=True)
        idx = _siguiente_indice(ruta_dir)
        for i, seq in enumerate(self.secuencias_sesion):
            np.save(os.path.join(ruta_dir, f"{idx + i}.npy"), seq)
        return len(self.secuencias_sesion)

    def _msg(self, texto: str, duracion: int = 45):
        self._msg_texto = texto
        self._msg_ticks = duracion

    def tick_y_obtener_msg(self) -> str:
        if self._msg_ticks > 0:
            self._msg_ticks -= 1
            return self._msg_texto
        self._msg_texto = ""
        return ""


# ─── Ventana de cámara ────────────────────────────────────────────────────────

def abrir_camara(nombre: str, tipo: str, modalidad: str):
    grabador = Grabador(nombre, tipo, modalidad)
    cap      = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("\n  [ERROR] No se pudo abrir la cámara.")
        return

    tipo_hud = TIPO_LABEL.get(tipo, tipo)
    mod_hud  = MOD_LABEL.get(modalidad, modalidad)
    TITULO   = f"Handly — {nombre}  [{tipo_hud}]  ESC: guardar y salir"
    cv2.namedWindow(TITULO)
    cv2.setMouseCallback(TITULO, grabador.mouse_callback)

    with mp_hands.Hands(
        model_complexity=1, max_num_hands=2,
        min_detection_confidence=CONFIDENCE,
        min_tracking_confidence=CONFIDENCE,
    ) as hands, mp_face.FaceMesh(
        max_num_faces=1, refine_landmarks=False,
        min_detection_confidence=CONFIDENCE,
        min_tracking_confidence=CONFIDENCE,
    ) as face_mesh:

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.flip(frame, 1)

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb.flags.writeable = False
            res_hands = hands.process(rgb)
            res_face  = face_mesh.process(rgb)
            rgb.flags.writeable = True

            vis = frame.copy()
            h, w = vis.shape[:2]

            if modalidad != "manos" and res_face.multi_face_landmarks:
                for fl in res_face.multi_face_landmarks:
                    mp_drawing.draw_landmarks(vis, fl, mp_face.FACEMESH_TESSELATION,
                                              landmark_drawing_spec=None,
                                              connection_drawing_spec=_FACE_TESS)
                    mp_drawing.draw_landmarks(vis, fl, mp_face.FACEMESH_CONTOURS,
                                              landmark_drawing_spec=_FACE_DOT,
                                              connection_drawing_spec=_FACE_CONN)

            if modalidad != "rostro" and res_hands.multi_hand_landmarks:
                for hl in res_hands.multi_hand_landmarks:
                    mp_drawing.draw_landmarks(vis, hl, mp_hands.HAND_CONNECTIONS,
                                              mp_styles.get_default_hand_landmarks_style(),
                                              mp_styles.get_default_hand_connections_style())

            lm = extraer_landmarks(res_hands, res_face)
            grabador.procesar(lm)

            cv2.putText(vis,
                f"{nombre.upper()}  |  {tipo_hud}  |  {mod_hud}  |  Sesion: {len(grabador.secuencias_sesion)}",
                (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (200, 230, 255), 1)

            cv2.putText(vis, "Click Izq = capturar muestra",
                        (10, h - 45), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (100, 255, 150), 2)

            msg = grabador.tick_y_obtener_msg()
            if msg:
                (tw, th), _ = cv2.getTextSize(msg, cv2.FONT_HERSHEY_SIMPLEX, 0.75, 2)
                tx, ty = (w - tw) // 2, h // 2
                cv2.rectangle(vis, (tx - 10, ty - th - 10), (tx + tw + 10, ty + 10),
                               (20, 20, 20), -1)
                cv2.putText(vis, msg, (tx, ty),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.75, (100, 255, 180), 2)

            instr = "ESC: Guardar y salir | Click Izq: Capturar muestra | Click Der: Borrar ultima"
            cv2.rectangle(vis, (0, h - 32), (w, h), (15, 15, 15), -1)
            cv2.putText(vis, instr, (8, h - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.40, (160, 160, 160), 1)

            cv2.imshow(TITULO, vis)
            if cv2.waitKey(1) & 0xFF == 27:
                break

    cap.release()
    cv2.destroyAllWindows()

    n = len(grabador.secuencias_sesion)
    if n == 0:
        print("\n  No se grabó ninguna muestra en esta sesión.")
        return

    ruta_dir = _ruta_sena(tipo, modalidad, nombre)
    print(f"\n  ┌─────────────────────────────────────────────────────┐")
    print(f"  │  Has grabado {n:2} muestra(s).                         │")
    print(f"  │  Tipo: {tipo:<10}   Modalidad: {modalidad:<8}            │")
    print(f"  └─────────────────────────────────────────────────────┘")
    resp = input("  ¿Deseas guardarlas de forma permanente? (s/n): ").strip().lower()

    if resp == "s":
        guardadas = grabador.guardar()
        total     = _siguiente_indice(ruta_dir)
        print(f"  ✓ {guardadas} muestra(s) guardadas en {ruta_dir}/  (total: {total})")
    else:
        print("  ✗ Muestras descartadas. Volviendo al menú.")


# ─── Señas dinámicas — multi-referencia ──────────────────────────────────────

def _n_referencias_din(nombre: str) -> int:
    ruta = os.path.join(DATASET_DIN, nombre)
    if not os.path.isdir(ruta):
        return 0
    return len([f for f in os.listdir(ruta) if f.endswith(".npy")])


def _listar_senas_dinamicas(retornar=False):
    os.makedirs(DATASET_DIN, exist_ok=True)
    senas = sorted([
        d for d in os.listdir(DATASET_DIN)
        if os.path.isdir(os.path.join(DATASET_DIN, d))
    ])

    if not senas:
        print("  (sin señas dinámicas)")
        return [] if retornar else None

    print()
    print("  ┌──────────────────────────────────────────────────────────────────┐")
    print("  │  #   Seña                           Referencias                  │")
    print("  ├──────────────────────────────────────────────────────────────────┤")
    for i, nombre in enumerate(senas, 1):
        n   = _n_referencias_din(nombre)
        bar = "█" * min(n, 15) + "░" * max(0, 15 - n)
        print(f"  │  {i:2}. {nombre:<33}  {bar} {n:3}             │")
    print("  └──────────────────────────────────────────────────────────────────┘")

    return senas if retornar else None


def grabar_referencia_dinamica():
    """Graba UNA referencia de 30 frames y la agrega al dataset multi-referencia."""
    os.makedirs(DATASET_DIN, exist_ok=True)

    senas = _listar_senas_dinamicas(retornar=True)
    print()
    print("  Ingresa el nombre de la seña (nueva o existente).")
    nombre = input("  Nombre: ").strip().lower().replace(" ", "_")
    if not nombre:
        print("  [!] Nombre vacío. Cancelado.")
        return

    dest_dir = os.path.join(DATASET_DIN, nombre)
    os.makedirs(dest_dir, exist_ok=True)
    n_existentes = _n_referencias_din(nombre)
    if n_existentes:
        print(f"  Seña '{nombre}' ya tiene {n_existentes} referencia(s). Se añadirá una más.")

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("  [ERROR] No se pudo abrir la cámara.")
        return

    grabando            = False
    en_cuenta_regresiva = False
    inicio_cuenta       = 0.0
    frames_grabados     = []

    print(f"\n  Cámara lista — seña '{nombre}'.")
    print(f"  Presiona 'g' para iniciar — {SEGUNDOS_CUENTA_REGRESIVA}s de cuenta regresiva")
    print(f"  y luego se capturan automáticamente {SEQUENCE_LENGTH} frames. ESC para salir.\n")

    with mp_hands.Hands(
        model_complexity=1, max_num_hands=2,
        min_detection_confidence=0.7, min_tracking_confidence=0.7,
    ) as hands:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            frame   = cv2.flip(frame, 1)
            rgb     = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)

            if results.multi_hand_landmarks:
                for hl in results.multi_hand_landmarks:
                    mp_drawing.draw_landmarks(frame, hl, mp_hands.HAND_CONNECTIONS)

            if grabando:
                frames_grabados.append(extraer_features_dinamicas(results))
                cv2.putText(frame, f"GRABANDO: {len(frames_grabados)}/{SEQUENCE_LENGTH}",
                            (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                cv2.putText(frame, f"Seña: {nombre}",
                            (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

                if len(frames_grabados) == SEQUENCE_LENGTH:
                    secuencia = normalizar_secuencia_dinamica(np.array(frames_grabados))
                    idx_nuevo = _siguiente_indice(dest_dir)
                    ruta_out  = os.path.join(dest_dir, f"{idx_nuevo}.npy")
                    np.save(ruta_out, secuencia)
                    print(f"\n  ✓ Referencia #{idx_nuevo} guardada → {ruta_out}")
                    print(f"  Total para '{nombre}': {idx_nuevo + 1} referencia(s)")
                    print(f"  Recalibra con: python entrenar_modelo.py --tipo dinamica")
                    break

            elif en_cuenta_regresiva:
                restante = SEGUNDOS_CUENTA_REGRESIVA - (time.time() - inicio_cuenta)
                if restante <= 0:
                    en_cuenta_regresiva = False
                    grabando            = True
                    frames_grabados     = []
                else:
                    cv2.putText(frame, f"Prepárate... {restante:.1f}s",
                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 165, 255), 2)
            else:
                cv2.putText(frame, f"'{nombre}' — presiona 'g' para grabar",
                            (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                cv2.putText(frame, f"Referencias actuales: {n_existentes}",
                            (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (180, 180, 180), 1)

            cv2.imshow("Handly — Grabar referencia dinámica", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("g") and not grabando and not en_cuenta_regresiva:
                en_cuenta_regresiva = True
                inicio_cuenta       = time.time()
            elif key == 27:
                break

    cap.release()
    cv2.destroyAllWindows()


def opcion_borrar_sena_dinamica():
    """Elimina todas las referencias de una seña dinámica del dataset."""
    senas = _listar_senas_dinamicas(retornar=True)
    if not senas:
        print("  No hay señas dinámicas que eliminar.")
        return

    sel = input("\n  Número de seña a BORRAR completamente: ").strip()
    if not sel.isdigit() or not (1 <= int(sel) <= len(senas)):
        print("  [!] Selección inválida.")
        return

    nombre = senas[int(sel) - 1]
    n      = _n_referencias_din(nombre)
    resp   = input(
        f"\n  ¿Eliminar '{nombre}' ({n} referencias)? No se puede deshacer. (s/n): "
    ).strip().lower()

    if resp == "s":
        import shutil as _shutil
        ruta = os.path.join(DATASET_DIN, nombre)
        _shutil.rmtree(ruta, ignore_errors=True)
        # También eliminar la plantilla web si existe
        maestra = os.path.join(MAESTRAS_DIR, f"{nombre}.npy")
        if os.path.isfile(maestra):
            os.remove(maestra)
        print(f"  ✓ Seña dinámica '{nombre}' eliminada del dataset.")
        print(f"  Recalibra con: python entrenar_modelo.py --tipo dinamica")
    else:
        print("  Operación cancelada.")


# ─── Opciones del menú ────────────────────────────────────────────────────────

def _pedir_modalidad() -> str:
    while True:
        r = input("  Modalidad     [M] Manos  /  [R] Rostro  /  [A] Ambos : ").strip().upper()
        if r == "M": return "manos"
        if r == "R": return "rostro"
        if r == "A": return "ambos"
        print("  [!] Ingresa M, R o A.")


def opcion_nueva_sena():
    nombre = input("\n  Nombre de la nueva seña (ej: hola, a, b): ").strip().lower().replace(" ", "_")
    if not nombre:
        print("  [!] Nombre inválido.")
        return

    meta = cargar_metadata()
    if nombre in meta:
        print(f"  [!] '{nombre}' ya existe. Usa [2] para agregar más datos.")
        return

    print()
    tipo      = "estatica"
    modalidad = _pedir_modalidad()

    ruta_dir = _ruta_sena(tipo, modalidad, nombre)
    os.makedirs(ruta_dir, exist_ok=True)

    meta[nombre] = {
        "tipo":      tipo,
        "modalidad": modalidad,
        "ruta":      f"{tipo}/{modalidad}/{nombre}",
    }
    guardar_metadata(meta)

    print(f"\n  Seña '{nombre}' creada — {TIPO_LABEL[tipo]} / {MOD_LABEL[modalidad]}")
    print(f"  Carpeta: {ruta_dir}")
    print("  Abriendo cámara...")
    abrir_camara(nombre, tipo, modalidad)


def opcion_agregar_datos():
    senas = _listar_senas(retornar=True)
    if not senas:
        print("  No hay señas. Usa [1] para crear una.")
        return

    sel = input("\n  Número de seña a completar: ").strip()
    if not sel.isdigit() or not (1 <= int(sel) <= len(senas)):
        print("  [!] Selección inválida.")
        return

    nombre = senas[int(sel) - 1]
    meta   = cargar_metadata()
    info   = meta.get(nombre)

    if not info:
        print(f"  [!] No se encontraron metadatos para '{nombre}'.")
        print("      Define la modalidad:")
        tipo      = "estatica"
        modalidad = _pedir_modalidad()
        meta[nombre] = {
            "tipo":      tipo,
            "modalidad": modalidad,
            "ruta":      f"{tipo}/{modalidad}/{nombre}",
        }
        guardar_metadata(meta)
    else:
        tipo      = info["tipo"]
        modalidad = info["modalidad"]
        # Asegurar que tenga campo "ruta" (compatibilidad con datos pre-migración)
        if "ruta" not in info:
            meta[nombre]["ruta"] = f"{tipo}/{modalidad}/{nombre}"
            guardar_metadata(meta)

    ruta_dir = _ruta_desde_meta(meta[nombre], nombre)
    idx      = _siguiente_indice(ruta_dir)
    print(f"\n  '{nombre}' — continuando desde muestra {idx}")
    print(f"  {TIPO_LABEL[tipo]} / {MOD_LABEL[modalidad]}")
    abrir_camara(nombre, tipo, modalidad)


def opcion_borrar_sena():
    senas = _listar_senas(retornar=True)
    if not senas:
        print("  No hay señas que eliminar.")
        return

    sel = input("\n  Número de seña a BORRAR completamente: ").strip()
    if not sel.isdigit() or not (1 <= int(sel) <= len(senas)):
        print("  [!] Selección inválida.")
        return

    nombre = senas[int(sel) - 1]
    meta   = cargar_metadata()
    info   = meta.get(nombre, {})
    ruta_dir = _ruta_desde_meta(info, nombre)
    n        = _siguiente_indice(ruta_dir)

    resp = input(
        f"\n  ¿Eliminar '{nombre}' ({n} muestras)? No se puede deshacer. (s/n): "
    ).strip().lower()

    if resp == "s":
        if os.path.isdir(ruta_dir):
            shutil.rmtree(ruta_dir)
        meta.pop(nombre, None)
        guardar_metadata(meta)
        print(f"  ✓ Seña '{nombre}' eliminada del dataset y de los metadatos.")
    else:
        print("  Operación cancelada.")


# ─── Sub-menús ────────────────────────────────────────────────────────────────

def submenu_estaticas():
    while True:
        print()
        print("  ══════════════════ SEÑAS ESTÁTICAS ══════════════════")
        print("  Dataset LSTM — un frame por muestra, Hard Masking")
        print("  ─────────────────────────────────────────────────────")
        _listar_senas()
        print()
        print("  [1] Nueva seña")
        print("  [2] Agregar datos a seña existente")
        print("  [3] Borrar seña por completo")
        print("  [V] Volver al menú principal")
        print()

        opcion = input("  > ").strip().upper()

        if opcion == "1":
            opcion_nueva_sena()
        elif opcion == "2":
            opcion_agregar_datos()
        elif opcion == "3":
            opcion_borrar_sena()
        elif opcion == "V":
            break
        else:
            print("  [!] Opción no válida.")


def submenu_dinamicas():
    while True:
        print()
        print("  ══════════════════ SEÑAS DINÁMICAS ══════════════════")
        print("  Dataset multi-referencia DTW — 30 frames por referencia")
        print("  ─────────────────────────────────────────────────────")
        _listar_senas_dinamicas()
        print()
        print("  [1] Grabar nueva referencia")
        print("  [2] Borrar seña completa")
        print("  [V] Volver al menú principal")
        print()
        print("  Tras agregar referencias:")
        print("  → Recalibra con: python entrenar_modelo.py --tipo dinamica")
        print("  → Exporta web con: python convertir_modelo.py --plantillas")
        print()

        opcion = input("  > ").strip().upper()

        if opcion == "1":
            grabar_referencia_dinamica()
        elif opcion == "2":
            opcion_borrar_sena_dinamica()
        elif opcion == "V":
            break
        else:
            print("  [!] Opción no válida.")


# ─── Menú principal ───────────────────────────────────────────────────────────

def menu_principal():
    os.makedirs(DATASET_DIR, exist_ok=True)
    os.makedirs(MAESTRAS_DIR, exist_ok=True)

    while True:
        print()
        print("  ╔══════════════════════════════════════════════════╗")
        print("  ║     Handly — Recolector de Datos LSCh v4        ║")
        print("  ╚══════════════════════════════════════════════════╝")
        print()
        print("  [E] Señas ESTÁTICAS   (dataset LSTM — manos/rostro/ambos)")
        print("  [D] Señas DINÁMICAS   (plantillas DTW — movimiento de manos)")
        print("  [S] Salir")
        print()

        opcion = input("  > ").strip().upper()

        if opcion == "E":
            submenu_estaticas()
        elif opcion == "D":
            submenu_dinamicas()
        elif opcion == "S":
            print("\n  Hasta luego.\n")
            break
        else:
            print("  [!] Opción no válida. Ingresa E, D o S.")


# ─── Punto de entrada ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    menu_principal()
