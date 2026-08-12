# Handly — Entrenador de Lengua de Señas Chilena (LSCh)

Handly es una app web para **practicar Lengua de Señas Chilena frente a la cámara**
y recibir feedback inmediato. La validación gestual corre **en el navegador**
(MediaPipe + TensorFlow.js); el video no se envía a un servidor de IA.

| Módulo | Tipo | Reconocimiento (runtime) |
|---|---|---|
| **Palabras** | Dinámicas | DTW (migración a cliente; MVP puede usar `ml/dinamico/servidor.py`) |
| **Letras** | Estáticas (manos) | LSTM en TensorFlow.js |
| **Expresiones** | Estáticas (rostro) | LSTM en TensorFlow.js |

Arquitectura detallada: [docs/arquitectura.md](docs/arquitectura.md).

---

## Estructura del monorepo


```
Handly/
├── frontend/          App React + Vite (UI + MediaPipe + TF.js)
├── backend/           FastAPI + PostgreSQL (reservado; sin visión)
├── ml/
│   ├── estatico/      Entrenamiento LSTM letras/expresiones
│   └── dinamico/      Dataset DTW + servidor temporal del MVP
└── docs/              Documentación de proyecto
```

Cada componente tiene sus propias dependencias (`package.json` o `requirements.txt`).

---

## 1. Requisitos previos

| Herramienta | Versión | Para qué |
|---|---|---|
| [Node.js + npm](https://nodejs.org/) | Node 24.x / npm 11.x | `frontend/` |
| [Python](https://www.python.org/downloads/) | 3.11.x | Solo `ml/` (entrenar / MVP dinámico) |
| Cámara web | — | Práctica de señas |

---

## 2. Correr la app web (desarrollo típico)

### Frontend

```bash
cd frontend
npm install
npm run dev          # desarrollo con Vite
# o
npm run build        # genera frontend/dist
```

### Señas dinámicas (MVP temporal)

Mientras el scoring de Palabras migra al navegador, el servidor FastAPI en
`ml/dinamico/` sirve el build y el WebSocket `/ws`:

```bash
cd frontend && npm run build && cd ..

cd ml/dinamico
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
python preparar_dataset.py     # si aún no existe data/cache.pkl
python servidor.py
```

Abre **http://127.0.0.1:8000**.

- **Letras / Expresiones:** evaluación en el navegador (TF.js).
- **Palabras:** evaluación vía WebSocket al servidor temporal (misma lógica que `practicar.py`).

---

## 3. Machine Learning (offline)

### Letras y expresiones — `ml/estatico/`

```bash
cd ml/estatico
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python recolector_datos.py
python entrenar_modelo.py --modalidad manos
python testear_modelo.py
```

Detalle: [ml/estatico/README.md](ml/estatico/README.md).

### Palabras (dataset DTW) — `ml/dinamico/`

```bash
cd ml/dinamico
python capturar_sena.py <nombre_de_la_seña>
python preparar_dataset.py
```

Detalle: [ml/dinamico/README.md](ml/dinamico/README.md).

Tras agregar una seña dinámica, regístrala en
[frontend/src/data/modulos.js](frontend/src/data/modulos.js).

---

## 4. Backend

Carpeta [backend/](backend/) reservada para FastAPI (cuentas, cursos, gamificación,
reportes). No procesa video ni landmarks.

---

## Referencias

- [Pham Chinh Huu et al. — Human Action Recognition Using DTW](https://www.researchgate.net/publication/290440452)
- [MediaPipe — Pose classification](https://google.github.io/mediapipe/solutions/pose_classification.html)
- Base original: https://www.sicara.ai/blog/sign-language-recognition-using-mediapipe
