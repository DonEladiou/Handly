# Arquitectura Handly

## Principio

**Edge computing:** el video de la cámara no sale del dispositivo. MediaPipe
extrae landmarks en el navegador; el clasificador (TensorFlow.js / DTW en JS)
opera sobre coordenadas numéricas.

## Monorepo

```
Handly/
├── frontend/     App web React + Vite. Inferencia en runtime (MediaPipe, TF.js).
├── backend/      FastAPI + PostgreSQL. Negocio (cursos, gamificación, reportes).
├── ml/           Entrenamiento y tooling offline (no corre en producción).
│   ├── estatico/ LSTM letras / expresiones → export a frontend/public/tfjs_model*
│   └── dinamico/ Dataset DTW, capturas, servidor temporal del MVP
└── docs/         Documentación de proyecto
```

## Flujo de práctica (objetivo)

1. Usuario activa la cámara en `frontend/`.
2. `@mediapipe/tasks-vision` obtiene landmarks (manos / rostro).
3. Clasificación local (TF.js estático o DTW dinámico en JS).
4. El backend solo recibe resultados (score, seña, progreso) — nunca frames.

## MVP actual (transición)

Las **letras** y **expresiones** ya evalúan en el navegador.
Las **palabras** (dinámicas) aún pueden usar `ml/dinamico/servidor.py` vía
WebSocket mientras se completa la migración DTW al cliente
(`frontend/src/deteccion/`).
