"""
Handly — Entrenamiento / Calibración LSCh

Entrena el clasificador LSTM de señas estáticas (manos / rostro / ambos)
y calibra el motor DTW de señas dinámicas.

Uso:
    python entrenar_modelo.py                          # LSTM estáticas, todas las modalidades
    python entrenar_modelo.py --modalidad manos        # LSTM estáticas, solo manos
    python entrenar_modelo.py --tipo dinamica          # Calibración DTW (dinámica)
    python entrenar_modelo.py --tipo todos             # LSTM estáticas + calibración DTW

Genera (estáticas):
    modelo/modelo_estatica{_modalidad}.h5
    modelo/clases_estatica{_modalidad}.txt
    modelo/config_estatica{_modalidad}.json

Genera (dinámicas):
    modelo/calibracion_dinamica.json    ← baselines por seña + índice medoide
    maestras/{seña}.npy                 ← medoide (plantilla web)
"""

import os
import sys
import json
import random
import argparse
from datetime import datetime
import numpy as np
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import tensorflow as tf

# Fijar semillas para reproducibilidad
_SEED = 42
os.environ['PYTHONHASHSEED'] = str(_SEED)
os.environ['TF_DETERMINISTIC_OPS'] = '1'
random.seed(_SEED)
np.random.seed(_SEED)
tf.random.set_seed(_SEED)
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout, BatchNormalization
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau, ModelCheckpoint
from tensorflow.keras.utils import to_categorical

from handly_utils import (
    aplicar_weighting,
    FEATURE_SIZE, SEQUENCE_LENGTH, FACE_END,
    ruta_sena as _calcular_ruta,
)
from geometria_avanzada import (
    _angulos_de_una_mano, _normal_palma,
    _TRAYECTORIA_INICIO, _ORIENTACION_INICIO, _MUNECA_IDX,
    N_ANGULOS, N_TRAYECTORIA, N_ORIENTACION, N_FEATURES_MANO,
    normalizar_secuencia_dinamica, calcular_dtw,
)

# ─── Configuración ─────────────────────────────────────────────────────────────
DATASET_DIR    = "dataset"
DATASET_DIN    = os.path.join(DATASET_DIR, "dinamica", "manos")
MAESTRAS_DIR   = "maestras"
MODELO_DIR     = "modelo"
METADATA_FILE  = os.path.join(DATASET_DIR, "senas_metadata.json")
CALIB_JSON     = os.path.join(MODELO_DIR, "calibracion_dinamica.json")
TOLERANCIA_DIN = 2.5

EPOCHS       = 100
BATCH_SIZE   = 32
TEST_SIZE    = 0.20
RANDOM_STATE = 42
HAND_WEIGHT  = 5.0   # amplificación de manos en modalidad "ambos"

os.makedirs(MODELO_DIR, exist_ok=True)


# ─── 1. Metadata ────────────────────────────────────────────────────────────────

def cargar_metadata() -> dict:
    if os.path.isfile(METADATA_FILE):
        with open(METADATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


# ─── 2. Carga de dataset ────────────────────────────────────────────────────────

def _ruta_desde_meta(info: dict, nombre: str) -> str:
    if "ruta" in info:
        return os.path.join(DATASET_DIR, info["ruta"])
    tipo      = info.get("tipo",      "estatica")
    modalidad = info.get("modalidad", "ambos")
    return _calcular_ruta(DATASET_DIR, tipo, modalidad, nombre)


def cargar_dataset(tipo_filtro: str, modalidad_filtro: str | None = None):
    filtro_s = f"{tipo_filtro.upper()}" + (f" / {modalidad_filtro.upper()}" if modalidad_filtro else "")
    print(f"\n[1/5] Cargando dataset — {filtro_s}...")
    meta = cargar_metadata()

    if not os.path.isdir(DATASET_DIR):
        raise FileNotFoundError(
            f"No se encontró '{DATASET_DIR}'. Ejecuta recolector_datos.py primero."
        )

    palabras = sorted([
        nombre for nombre, info in meta.items()
        if info.get("tipo") == tipo_filtro
        and (modalidad_filtro is None or info.get("modalidad") == modalidad_filtro)
    ])

    if len(palabras) < 2:
        raise ValueError(
            f"Se necesitan al menos 2 señas para entrenar.\n"
            f"Señas encontradas: {palabras}"
        )

    print(f"  Clases encontradas ({len(palabras)}): {palabras}\n")

    X, y = [], []

    for label, nombre in enumerate(palabras):
        info      = meta[nombre]
        modalidad = info.get("modalidad", "ambos")
        ruta_p    = _ruta_desde_meta(info, nombre)

        if not os.path.isdir(ruta_p):
            print(f"  [ADVERTENCIA] Carpeta no encontrada: {ruta_p}")
            continue

        archivos  = sorted([f for f in os.listdir(ruta_p) if f.endswith(".npy")])
        cargados  = 0

        for archivo in archivos:
            seq = np.load(os.path.join(ruta_p, archivo)).astype(np.float32)

            if seq.ndim != 2 or seq.shape[1] != FEATURE_SIZE:
                print(f"    [skip] {archivo} — shape inesperado: {seq.shape}")
                continue

            # Normalizar shape → siempre (30, 1530)
            if seq.shape[0] == 1:
                seq = np.tile(seq, (SEQUENCE_LENGTH, 1))   # (1,1530) → (30,1530)
            elif seq.shape[0] == SEQUENCE_LENGTH:
                pass   # ya tiene 30 frames (grabado con recolector antiguo)
            else:
                print(f"    [skip] {archivo} — frames inesperados: {seq.shape[0]}")
                continue

            # Aplicar feature weighting (solo afecta modalidad "ambos")
            seq = aplicar_weighting(seq, modalidad, hand_weight=HAND_WEIGHT)

            X.append(seq)
            y.append(label)
            cargados += 1

        mod_s = {"manos": "MANOS", "rostro": "ROSTRO", "ambos": "AMBOS"}.get(modalidad, "?")
        print(f"  [EST][{mod_s}] {nombre:<20} {cargados:3} muestras cargadas")

    if len(X) == 0:
        raise ValueError("No se cargaron muestras válidas.")

    # Filtrar clases sin datos y remap ear labels a 0..N-1
    clases_presentes = sorted(set(y))
    if len(clases_presentes) < len(palabras):
        excluidas = [palabras[i] for i in range(len(palabras)) if i not in clases_presentes]
        print(f"\n  [!] Sin datos — excluidas del entrenamiento: {excluidas}")
        palabras = [palabras[i] for i in clases_presentes]
        label_map = {old: new for new, old in enumerate(clases_presentes)}
        y = [label_map[yi] for yi in y]

    X = np.array(X, dtype=np.float32)
    y = np.array(y, dtype=np.int32)
    print(f"\n  Dataset cargado: {X.shape[0]} muestras, {len(palabras)} clases, shape: {X.shape[1:]}")
    return X, y, palabras


# ─── 3. Preprocesamiento ────────────────────────────────────────────────────────

def preprocesar(X, y, n_clases):
    print("\n[2/5] Preprocesando datos...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )
    y_train_cat = to_categorical(y_train, num_classes=n_clases)
    y_test_cat  = to_categorical(y_test,  num_classes=n_clases)
    print(f"  Train: {X_train.shape[0]} muestras | Test: {X_test.shape[0]} muestras")
    return X_train, X_test, y_train_cat, y_test_cat, y_test


# ─── 4. Arquitecturas ───────────────────────────────────────────────────────────

def construir_modelo_estatico(n_clases: int):
    """
    LSTM para señas estáticas — input: (30, 1530).
    El frame se replica 30 veces durante la carga, igual que en el tester.
    Usar LSTM (no MLP) porque ver el mismo frame 30 veces produce certeza
    alta gracias a la acumulación temporal del LSTM — el truco que daba 90%+.
    """
    print("\n[3/5] Construyendo modelo LSTM (estático)...")
    modelo = Sequential([
        LSTM(128, return_sequences=True, input_shape=(SEQUENCE_LENGTH, FEATURE_SIZE)),
        BatchNormalization(),
        Dropout(0.3),
        LSTM(64, return_sequences=False),
        BatchNormalization(),
        Dropout(0.3),
        Dense(64, activation='relu'),
        Dropout(0.4),
        Dense(n_clases, activation='softmax'),
    ], name="handly_lstm_estatico")

    modelo.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss='categorical_crossentropy',
        metrics=['accuracy'],
    )
    modelo.summary()
    return modelo


# ─── 5. Entrenamiento ───────────────────────────────────────────────────────────

def entrenar(modelo, tipo: str, X_train, y_train_cat, X_test, y_test_cat):
    print("\n[4/5] Entrenando...")
    checkpoint_path = os.path.join(MODELO_DIR, f"checkpoint_best_{tipo}.h5")
    callbacks = [
        # OJO: monitorear 'val_accuracy' es un error sutil — la accuracy se satura
        # en 100% a los pocos epochs y restore_best_weights se queda pegado en el
        # PRIMER epoch que llega a 1.0 (porque 1.0 nunca vuelve a ser "mejor" que
        # 1.0), descartando todo el entrenamiento posterior que sigue bajando el
        # loss y mejorando la confianza real del softmax. 'val_loss' es continuo
        # y captura esa mejora de calibración aunque la accuracy ya esté en el tope.
        EarlyStopping(monitor='val_loss', patience=15,
                      restore_best_weights=True, verbose=1),
        ReduceLROnPlateau(monitor='val_loss', factor=0.5,
                          patience=7, min_lr=1e-6, verbose=1),
        ModelCheckpoint(filepath=checkpoint_path,
                        monitor='val_loss', save_best_only=True, verbose=0),
    ]
    historia = modelo.fit(
        X_train, y_train_cat,
        validation_data=(X_test, y_test_cat),
        epochs=EPOCHS,
        batch_size=BATCH_SIZE,
        callbacks=callbacks,
        verbose=1,
    )
    return historia


# ─── 6. Evaluación y guardado ───────────────────────────────────────────────────

def _registrar_nuevo_en_semillas(modalidad: str, palabras: list, acc: float):
    """Escribe los datos del entrenamiento reciente como 'nuevo' en semillas/registro.json."""
    if modalidad not in ("manos", "rostro"):
        return
    semillas_dir  = "semillas"
    registro_path = os.path.join(semillas_dir, "registro.json")
    if os.path.isfile(registro_path):
        with open(registro_path, encoding="utf-8") as f:
            reg = json.load(f)
    else:
        reg = {}
    for m in ("manos", "rostro"):
        reg.setdefault(m, {"bueno": None, "nuevo": None, "historial": []})
    reg[modalidad]["nuevo"] = {
        "accuracy": float(acc),
        "fecha":    datetime.now().isoformat(timespec="seconds"),
        "clases":   palabras,
    }
    os.makedirs(semillas_dir, exist_ok=True)
    with open(registro_path, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)
    print(f"  Semilla NUEVO actualizada en: {registro_path}")


def guardar_config(tipo: str, modalidad: str, palabras: list):
    config = {
        "tipo":            tipo,
        "modalidad":       modalidad,
        "clases":          palabras,
        "hand_weight":     HAND_WEIGHT,
        "feature_size":    FEATURE_SIZE,
        "face_end":        FACE_END,
        "sequence_length": SEQUENCE_LENGTH,
    }
    sufijo = f"_{modalidad}" if modalidad else ""
    ruta = os.path.join(MODELO_DIR, f"config_{tipo}{sufijo}.json")
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    print(f"  Config guardada en: {ruta}")


def evaluar_y_guardar(modelo, historia, tipo: str, modalidad: str,
                      X_test, y_test_cat, y_test_raw, palabras):
    print("\n[5/5] Evaluando y guardando...")

    loss, acc = modelo.evaluate(X_test, y_test_cat, verbose=0)
    print(f"\n  Accuracy en test: {acc:.4f} ({acc*100:.2f}%)")
    print(f"  Loss en test:     {loss:.4f}")

    y_pred = np.argmax(modelo.predict(X_test, verbose=0), axis=1)
    print("\n  Reporte de clasificación:")
    print(classification_report(y_test_raw, y_pred, target_names=palabras))

    sufijo = f"_{modalidad}" if modalidad else ""
    ruta_modelo = os.path.join(MODELO_DIR, f"modelo_{tipo}{sufijo}.h5")
    modelo.save(ruta_modelo)
    print(f"\n  Modelo guardado en: {ruta_modelo}")

    ruta_clases = os.path.join(MODELO_DIR, f"clases_{tipo}{sufijo}.txt")
    with open(ruta_clases, "w", encoding="utf-8") as f:
        f.write("\n".join(palabras))
    print(f"  Clases guardadas en: {ruta_clases}")

    guardar_config(tipo, modalidad, palabras)
    _registrar_nuevo_en_semillas(modalidad, palabras, acc)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))
    ax1.plot(historia.history['accuracy'],     label='Train')
    ax1.plot(historia.history['val_accuracy'], label='Validation')
    ax1.set_title('Accuracy'); ax1.set_xlabel('Epoch'); ax1.legend()
    ax2.plot(historia.history['loss'],     label='Train')
    ax2.plot(historia.history['val_loss'], label='Validation')
    ax2.set_title('Loss'); ax2.set_xlabel('Epoch'); ax2.legend()
    plt.tight_layout()
    ruta_grafico = os.path.join(MODELO_DIR, f"curvas_{tipo}{sufijo}.png")
    plt.savefig(ruta_grafico, dpi=100)
    plt.close()
    print(f"  Gráfico guardado en: {ruta_grafico}")

    return acc


# ─── Calibración de señas dinámicas ────────────────────────────────────────────

def _cargar_referencias_dinamicas(signo: str) -> list:
    """Carga todos los .npy de dataset/dinamica/manos/{signo}/."""
    ruta = os.path.join(DATASET_DIN, signo)
    if not os.path.isdir(ruta):
        return []
    archivos = sorted([f for f in os.listdir(ruta) if f.endswith(".npy")])
    refs = []
    for arch in archivos:
        try:
            refs.append(np.load(os.path.join(ruta, arch)))
        except Exception as e:
            print(f"  [skip] {signo}/{arch}: {e}")
    return refs


def _calcular_baseline(referencias: list) -> float | None:
    n = len(referencias)
    if n < 2:
        return None
    distancias = [
        calcular_dtw(referencias[i], referencias[j])
        for i in range(n)
        for j in range(i + 1, n)
    ]
    return float(np.mean(distancias))


def _calcular_medoid(referencias: list) -> tuple[int, np.ndarray]:
    n = len(referencias)
    if n == 1:
        return 0, referencias[0]
    promedios = []
    for i in range(n):
        dists = [calcular_dtw(referencias[i], referencias[j]) for j in range(n) if j != i]
        promedios.append(float(np.mean(dists)))
    idx = int(np.argmin(promedios))
    return idx, referencias[idx]


def _registrar_nuevo_en_semillas_dinamica(calibracion: dict):
    semillas_dir  = "semillas"
    registro_path = os.path.join(semillas_dir, "registro.json")
    if os.path.isfile(registro_path):
        with open(registro_path, encoding="utf-8") as f:
            reg = json.load(f)
    else:
        reg = {}
    for m in ("manos", "rostro"):
        reg.setdefault(m, {"bueno": None, "nuevo": None, "historial": []})
    reg.setdefault("dinamica_manos", {"bueno": None, "nuevo": None, "historial": []})

    signos = list(calibracion["signos"].keys())
    reg["dinamica_manos"]["nuevo"] = {
        "fecha":    calibracion["fecha"],
        "n_signos": len(signos),
        "signos":   signos,
        "tipo":     "dinamica",
    }
    os.makedirs(semillas_dir, exist_ok=True)
    with open(registro_path, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)
    print(f"  Semilla NUEVO registrada → {registro_path}")


def calibrar_dinamicas():
    """
    Carga todas las referencias de dataset/dinamica/manos/, calcula baselines
    por seña (DTW pairwise), elige el medoide como plantilla web, y guarda
    modelo/calibracion_dinamica.json + maestras/{seña}.npy.
    """
    if not os.path.isdir(DATASET_DIN):
        print(f"  [!] No se encontró '{DATASET_DIN}'.")
        print(f"      Ejecuta primero: python migrar_dinamicas.py")
        return False

    signos = sorted([
        d for d in os.listdir(DATASET_DIN)
        if os.path.isdir(os.path.join(DATASET_DIN, d))
    ])

    if not signos:
        print(f"  [!] No hay señas en '{DATASET_DIN}'.")
        return False

    os.makedirs(MAESTRAS_DIR, exist_ok=True)
    os.makedirs(MODELO_DIR, exist_ok=True)

    calibracion = {"tolerancia": TOLERANCIA_DIN, "version": 1, "signos": {}}
    print(f"\n[1/3] Cargando referencias ({len(signos)} señas)...")

    for signo in signos:
        refs = _cargar_referencias_dinamicas(signo)
        if not refs:
            print(f"  [skip] {signo}: sin referencias")
            continue
        print(f"  {signo:<30} {len(refs):3} referencia(s)")
        calibracion["signos"][signo] = {
            "n_referencias": len(refs),
            "baseline":      None,
            "medoid_indice": 0,
        }
        calibracion["signos"][signo]["_refs"] = refs  # temporal

    print(f"\n[2/3] Calculando baselines (DTW pairwise)...")
    for signo, info in calibracion["signos"].items():
        refs = info.pop("_refs")
        baseline   = _calcular_baseline(refs)
        medoid_idx, medoid = _calcular_medoid(refs)

        np.save(os.path.join(MAESTRAS_DIR, f"{signo}.npy"), medoid)

        info["baseline"]      = baseline
        info["medoid_indice"] = medoid_idx

        b_s = f"{baseline:.4f}" if baseline is not None else "N/A (1 ref)"
        print(f"  {signo:<30} baseline={b_s}  medoid={medoid_idx}")

    calibracion["fecha"] = datetime.now().isoformat(timespec="seconds")
    with open(CALIB_JSON, "w", encoding="utf-8") as f:
        json.dump(calibracion, f, ensure_ascii=False, indent=2)

    print(f"\n[3/3] Calibración guardada → {CALIB_JSON}")
    _registrar_nuevo_en_semillas_dinamica(calibracion)
    return True


# ─── Punto de entrada ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Entrenar/calibrar modelos Handly LSCh")
    parser.add_argument(
        "--modalidad",
        choices=["manos", "rostro", "ambos"],
        default=None,
        help="Modalidad LSTM a entrenar (solo con --tipo estatica).",
    )
    parser.add_argument(
        "--tipo",
        choices=["estatica", "dinamica", "todos"],
        default="estatica",
        help="Qué entrenar/calibrar: 'estatica' (LSTM), 'dinamica' (DTW baselines), 'todos' (ambos).",
    )
    args = parser.parse_args()

    # ── Calibración dinámica ──────────────────────────────────────────────────
    if args.tipo in ("dinamica", "todos"):
        print("=" * 60)
        print("  Handly — Calibración DINÁMICA (DTW multi-referencia)")
        print("=" * 60)
        ok = calibrar_dinamicas()
        if ok:
            print("\n" + "=" * 60)
            print("  Calibración dinámica completada.")
            print("  Exporta plantillas a la web: python convertir_modelo.py --plantillas")
            print("=" * 60)
        if args.tipo == "dinamica":
            sys.exit(0)

    # ── Entrenamiento LSTM estático ──────────────────────────────────────────
    if args.tipo in ("estatica", "todos"):
        tipo      = "estatica"
        modalidad = args.modalidad
        sufijo    = f"_{modalidad}" if modalidad else ""

        print()
        print("=" * 60)
        mod_s = modalidad.upper() if modalidad else "TODAS"
        print(f"  Handly — Entrenamiento ESTÁTICA / {mod_s}")
        print("=" * 60)

        try:
            X, y, palabras = cargar_dataset(tipo, modalidad)
            n_clases = len(palabras)

            X_train, X_test, y_train_cat, y_test_cat, y_test_raw = preprocesar(X, y, n_clases)

            modelo = construir_modelo_estatico(n_clases)

            historia = entrenar(modelo, tipo, X_train, y_train_cat, X_test, y_test_cat)
            acc = evaluar_y_guardar(modelo, historia, tipo, modalidad,
                                    X_test, y_test_cat, y_test_raw, palabras)

            print("\n" + "=" * 60)
            print(f"  Entrenamiento completado. Accuracy: {acc*100:.2f}%")
            print(f"  Archivos generados:")
            print(f"    modelo/modelo_{tipo}{sufijo}.h5")
            print(f"    modelo/clases_{tipo}{sufijo}.txt")
            print(f"    modelo/config_{tipo}{sufijo}.json")
            print("=" * 60)

        except Exception as e:
            print(f"\n[ERROR] {e}")
            raise
