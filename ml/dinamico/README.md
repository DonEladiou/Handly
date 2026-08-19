# ml/dinamico — Señas dinámicas (offline + servidor temporal)

Arquitectura de la app y catálogo: [README de la raíz](../../README.md).

Pipeline **offline** de palabras con movimiento (DTW). **No es el backend de producto** (eso es Supabase). Incluye un servidor Python temporal solo para el WebSocket de scoring de Palabras mientras el cliente termina la migración DTW.

> Objetivo: inferencia 100% en el navegador (`frontend/src/deteccion/`).

## Requisitos

- Python 3.11.x
- Cámara web (para capturar / practicar)

```bash
cd ml/dinamico
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate
pip install -r requirements.txt
```

## Flujo de trabajo

```bash
# 1. Grabar videos de referencia
python capturar_sena.py hola

# 2. Extraer landmarks y generar cache.pkl
python preparar_dataset.py

# 3a. Probar desde escritorio (OpenCV)
python practicar.py

# 3b. Servir la app web (build del frontend + WebSocket /ws)
#     Antes: cd ../../frontend && npm install && npm run build
python servidor.py
# → http://127.0.0.1:8000
```

## Estructura

```
ml/dinamico/
├── servidor.py          Python temporal: sirve frontend/dist + WS /ws (palabras)
├── practicar.py         Práctica por terminal/OpenCV
├── capturar_sena.py     Graba videos en data/videos/
├── preparar_dataset.py  Genera data/cache.pkl
├── sign_recorder.py     Scoring DTW
├── webcam_manager.py    UI OpenCV
├── models/              SignModel / HandModel / PoseModel
├── utils/               MediaPipe, landmarks, DTW
├── data/
│   ├── videos/          MP4 de referencia
│   ├── dataset/         Landmarks .pickle
│   └── cache.pkl        Cache listo para scoring (generado)
└── requirements.txt
```

Dependencias: `ml/dinamico/requirements.txt`.
