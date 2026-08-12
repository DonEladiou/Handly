"""
Handly — Gestor de Semillas de Entrenamiento

Compara el modelo entrenado recientemente (NUEVO) con el aprobado
(BUENO) y permite promover, restaurar o consultar el historial.

  semillas/
    registro.json            <- fuente de verdad
    bueno/manos/             <- copia del modelo aprobado para manos
    bueno/rostro/            <- copia del modelo aprobado para rostro
    historial/manos/001_.../  <- versiones archivadas con ID incremental
    historial/rostro/...

Uso:
    python guardar_semilla.py
"""

import os
import json
import shutil
from datetime import datetime

MODELO_DIR    = "modelo"
MAESTRAS_DIR  = "maestras"
SEMILLAS_DIR  = "semillas"
REGISTRO      = os.path.join(SEMILLAS_DIR, "registro.json")
CALIB_JSON    = os.path.join(MODELO_DIR, "calibracion_dinamica.json")
MODALIDADES_EST   = ["manos", "rostro"]          # modalidades LSTM estáticas
MODALIDADES_EXTRA = ["dinamica_manos"]           # calibración dinámica
MODALIDADES       = MODALIDADES_EST + MODALIDADES_EXTRA


# ─── Registro ──────────────────────────────────────────────────────────────────

def cargar_registro() -> dict:
    if os.path.isfile(REGISTRO):
        with open(REGISTRO, encoding="utf-8") as f:
            reg = json.load(f)
    else:
        reg = {}
    for m in MODALIDADES:
        reg.setdefault(m, {"bueno": None, "nuevo": None, "historial": []})
    return reg


def _es_dinamica(modalidad: str) -> bool:
    return modalidad in MODALIDADES_EXTRA


def guardar_registro(reg: dict):
    os.makedirs(SEMILLAS_DIR, exist_ok=True)
    with open(REGISTRO, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)


# ─── Formateo ──────────────────────────────────────────────────────────────────

def fmt_fecha(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")
    except Exception:
        return iso or "—"


def linea_info(info: dict | None, etiqueta: str) -> str:
    if info is None:
        return f"  [{etiqueta:<5}]  (vacío — aún no guardado)"
    fec = fmt_fecha(info.get("fecha", ""))
    if info.get("tipo") == "dinamica":
        n = info.get("n_signos", len(info.get("signos", [])))
        return f"  [{etiqueta:<5}]  {n} señas din.  |  {fec}"
    raw_acc = info.get("accuracy")
    acc_s   = f"{raw_acc * 100:.2f}%" if raw_acc is not None else "acc. no registrada"
    n       = len(info.get("clases", []))
    return f"  [{etiqueta:<5}]  {acc_s}  |  {n} señas  |  {fec}"


# ─── Rutas de archivos ─────────────────────────────────────────────────────────

def rutas_activo(modalidad: str) -> dict:
    return {
        "h5":     os.path.join(MODELO_DIR, f"modelo_estatica_{modalidad}.h5"),
        "clases": os.path.join(MODELO_DIR, f"clases_estatica_{modalidad}.txt"),
        "config": os.path.join(MODELO_DIR, f"config_estatica_{modalidad}.json"),
    }


def dir_bueno(modalidad: str) -> str:
    return os.path.join(SEMILLAS_DIR, "bueno", modalidad)


def dir_historial_entry(modalidad: str, id_: int, fecha_iso: str) -> str:
    ts = datetime.fromisoformat(fecha_iso).strftime("%Y%m%d_%H%M")
    return os.path.join(SEMILLAS_DIR, "historial", modalidad, f"{id_:03d}_{ts}")


def copiar_dir(src: str, dst: str):
    os.makedirs(dst, exist_ok=True)
    for nombre in os.listdir(src):
        shutil.copy2(os.path.join(src, nombre), os.path.join(dst, nombre))


def copiar_activo_a(destino: str, modalidad: str):
    os.makedirs(destino, exist_ok=True)
    for ruta in rutas_activo(modalidad).values():
        if os.path.isfile(ruta):
            shutil.copy2(ruta, os.path.join(destino, os.path.basename(ruta)))


# ── Archivos activos para calibración dinámica ──────────────────────────────

def _archivos_activos_dinamica() -> list[str]:
    """Lista los archivos que componen el estado activo de la calibración dinámica."""
    archivos = []
    if os.path.isfile(CALIB_JSON):
        archivos.append(CALIB_JSON)
    if os.path.isdir(MAESTRAS_DIR):
        for f in os.listdir(MAESTRAS_DIR):
            if f.endswith(".npy"):
                archivos.append(os.path.join(MAESTRAS_DIR, f))
    return archivos


def copiar_activo_dinamica_a(destino: str):
    """Copia calibracion_dinamica.json + maestras/*.npy al destino."""
    os.makedirs(destino, exist_ok=True)
    os.makedirs(os.path.join(destino, "maestras"), exist_ok=True)
    if os.path.isfile(CALIB_JSON):
        shutil.copy2(CALIB_JSON, os.path.join(destino, os.path.basename(CALIB_JSON)))
    if os.path.isdir(MAESTRAS_DIR):
        for f in os.listdir(MAESTRAS_DIR):
            if f.endswith(".npy"):
                shutil.copy2(
                    os.path.join(MAESTRAS_DIR, f),
                    os.path.join(destino, "maestras", f),
                )


def restaurar_dinamica_desde(src: str) -> bool:
    """Restaura calibracion_dinamica.json + maestras/*.npy desde src/."""
    calib_src = os.path.join(src, "calibracion_dinamica.json")
    if not os.path.isfile(calib_src):
        print(f"\n  [!] No hay calibración guardada en {src}")
        return False
    os.makedirs(MODELO_DIR, exist_ok=True)
    os.makedirs(MAESTRAS_DIR, exist_ok=True)
    shutil.copy2(calib_src, CALIB_JSON)
    maestras_src = os.path.join(src, "maestras")
    if os.path.isdir(maestras_src):
        for f in os.listdir(maestras_src):
            if f.endswith(".npy"):
                shutil.copy2(os.path.join(maestras_src, f), os.path.join(MAESTRAS_DIR, f))
    return True


# ─── Acciones ──────────────────────────────────────────────────────────────────

def promover(modalidad: str, reg: dict) -> bool:
    """Promueve el NUEVO a BUENO, archivando el bueno anterior."""
    info_nuevo = reg[modalidad].get("nuevo")
    if info_nuevo is None:
        print(f"\n  [!] No hay modelo NUEVO registrado para {modalidad}.")
        if _es_dinamica(modalidad):
            print(f"      Calibra primero: python entrenar_modelo.py --tipo dinamica")
        else:
            print(f"      Entrena primero: python entrenar_modelo.py --modalidad {modalidad}")
        return False

    # Verificar que los archivos activos existen
    if _es_dinamica(modalidad):
        if not os.path.isfile(CALIB_JSON):
            print(f"\n  [!] Archivo no encontrado: {CALIB_JSON}")
            print(f"      Calibra primero: python entrenar_modelo.py --tipo dinamica")
            return False
    else:
        if not os.path.isfile(rutas_activo(modalidad)["h5"]):
            print(f"\n  [!] Archivo no encontrado: {rutas_activo(modalidad)['h5']}")
            print(f"      Vuelve a entrenar: python entrenar_modelo.py --modalidad {modalidad}")
            return False

    # 1. Archivar bueno anterior (si existe)
    info_bueno = reg[modalidad].get("bueno")
    if info_bueno is not None:
        hist     = reg[modalidad]["historial"]
        nuevo_id = (hist[-1]["id"] + 1) if hist else 1
        dst_hist = dir_historial_entry(modalidad, nuevo_id, info_bueno["fecha"])
        src_bueno = dir_bueno(modalidad)
        if os.path.isdir(src_bueno):
            copiar_dir(src_bueno, dst_hist)
        entry = {
            "id":      nuevo_id,
            "fecha":   info_bueno["fecha"],
            "carpeta": dst_hist,
        }
        if _es_dinamica(modalidad):
            entry["n_signos"] = info_bueno.get("n_signos", 0)
            entry["signos"]   = info_bueno.get("signos", [])
        else:
            entry["accuracy"] = info_bueno.get("accuracy")
            entry["clases"]   = info_bueno.get("clases", [])
        reg[modalidad]["historial"].append(entry)
        print(f"\n  Bueno anterior archivado  →  {dst_hist}")

    # 2. Copiar estado activo → semillas/bueno/<modalidad>/
    dst = dir_bueno(modalidad)
    if _es_dinamica(modalidad):
        copiar_activo_dinamica_a(dst)
    else:
        copiar_activo_a(dst, modalidad)
    reg[modalidad]["bueno"] = dict(info_nuevo)
    guardar_registro(reg)
    print(f"  Nuevo guardado como BUENO  →  {dst}")
    return True


def restaurar(modalidad: str) -> bool:
    """Copia semillas/bueno/<modalidad>/ de vuelta al estado activo."""
    src = dir_bueno(modalidad)
    if not os.path.isdir(src) or not os.listdir(src):
        print("\n  [!] No hay copia BUENO guardada para esta modalidad.")
        return False

    if _es_dinamica(modalidad):
        ok = restaurar_dinamica_desde(src)
        if ok:
            print(f"\n  Calibración BUENO restaurada en  →  {MODELO_DIR}/  y  {MAESTRAS_DIR}/")
        return ok
    else:
        os.makedirs(MODELO_DIR, exist_ok=True)
        for nombre in os.listdir(src):
            shutil.copy2(os.path.join(src, nombre), os.path.join(MODELO_DIR, nombre))
        print(f"\n  Modelo BUENO restaurado en  →  {MODELO_DIR}/")
        return True


# ─── Pantallas ─────────────────────────────────────────────────────────────────

def limpiar():
    os.system("cls" if os.name == "nt" else "clear")


def pantalla_historial(modalidad: str, reg: dict):
    limpiar()
    hist = reg[modalidad].get("historial", [])
    print("=" * 60)
    print(f"  Historial — {modalidad.upper()}")
    print("=" * 60)
    if not hist:
        print("  (sin entradas aún)")
    for e in reversed(hist):
        acc = e.get("accuracy", 0) * 100
        fec = fmt_fecha(e.get("fecha", ""))
        n   = len(e.get("clases", []))
        print(f"  [{e['id']:03d}]  {acc:.2f}%  |  {n} señas  |  {fec}")
        print(f"         {e.get('carpeta', '—')}")
    print("=" * 60)
    input("  ENTER para volver...")


def pantalla_modalidad(modalidad: str):
    while True:
        reg = cargar_registro()
        info_bueno = reg[modalidad].get("bueno")
        info_nuevo  = reg[modalidad].get("nuevo")
        n_hist      = len(reg[modalidad].get("historial", []))

        limpiar()
        print("=" * 60)
        print(f"  Handly — Semillas / {modalidad.upper()}")
        print("=" * 60)
        print(linea_info(info_bueno, "BUENO"))
        print(linea_info(info_nuevo,  "NUEVO"))
        print("=" * 60)
        print("  [A] Actualizar BUENO con el NUEVO")
        if info_bueno is not None:
            print("  [R] Restaurar BUENO en modelo activo (modelo/)")
        if n_hist:
            print(f"  [H] Ver historial ({n_hist} versiones archivadas)")
        print("  [B] Volver")
        print("=" * 60)

        op = input("  Opción: ").strip().upper()

        if op == "A":
            print()
            print(linea_info(info_bueno, "BUENO"))
            print(linea_info(info_nuevo,  "NUEVO"))
            confirm = input("\n  ¿Actualizar BUENO con el NUEVO? (s/n): ").strip().lower()
            if confirm == "s":
                promover(modalidad, reg)
            input("\n  ENTER para continuar...")

        elif op == "R" and info_bueno is not None:
            confirm = input(
                "  ¿Restaurar el modelo BUENO en modelo/?\n"
                "  (Esto sobreescribe el modelo activo actual) (s/n): "
            ).strip().lower()
            if confirm == "s":
                restaurar(modalidad)
            input("\n  ENTER para continuar...")

        elif op == "H" and n_hist:
            pantalla_historial(modalidad, reg)

        elif op == "B":
            break


def pantalla_principal():
    etiquetas = {
        "manos":         "MANOS (LSTM estático)",
        "rostro":        "ROSTRO (LSTM estático)",
        "dinamica_manos":"DINÁMICA (calibración DTW)",
    }
    while True:
        reg = cargar_registro()

        limpiar()
        print("=" * 60)
        print("  Handly — Gestor de Semillas de Entrenamiento")
        print("=" * 60)
        for i, m in enumerate(MODALIDADES, 1):
            n_hist = len(reg[m].get("historial", []))
            hist_s = f"  ({n_hist} en historial)" if n_hist else ""
            label  = etiquetas.get(m, m.upper())
            print(f"\n  [{i}] {label}{hist_s}")
            print(linea_info(reg[m].get("bueno"), "BUENO"))
            print(linea_info(reg[m].get("nuevo"),  "NUEVO"))
        print("\n" + "=" * 60)
        print("  [S] Salir")
        print("=" * 60)

        op = input("  Opción: ").strip().upper()
        for i, m in enumerate(MODALIDADES, 1):
            if op == str(i):
                pantalla_modalidad(m)
                break
        else:
            if op == "S":
                print("\n  Hasta luego.\n")
                break


# ─── Punto de entrada ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    os.makedirs(SEMILLAS_DIR, exist_ok=True)
    pantalla_principal()
