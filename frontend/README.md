# frontend/

Cliente web de Handly (React + Vite).

## Rol

- UI de módulos, práctica y feedback.
- Captura de cámara y **toda la inferencia en runtime**:
  - `@mediapipe/tasks-vision` → landmarks
  - `@tensorflow/tfjs` → clasificación de señas estáticas
  - DTW en JS → señas dinámicas (en migración; ver `src/deteccion/`)

## Comandos

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173
npm run build    # genera dist/ (servido por ml/dinamico/servidor.py en el MVP)
```

Dependencias: `frontend/package.json`.

## Modelos embebidos

| Ruta | Origen |
|---|---|
| `public/tfjs_model/` | Export desde `ml/estatico/` (manos) |
| `public/tfjs_model_rostro/` | Export desde `ml/estatico/` (rostro) |
| `public/maestras_json/` | Plantillas de señas dinámicas |
