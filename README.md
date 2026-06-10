# Handly — Entrenador de Lengua de Señas Chilena (LSCh)

![License: MIT](https://img.shields.io/badge/license-MIT-green)

Handly es una app para **practicar Lengua de Señas Chilena frente a tu cámara** y
recibir al instante una nota de 0% a 100% de qué tan bien hiciste la seña.

El proyecto tiene tres módulos de práctica:

| Módulo | Tipo de seña | Señas incluidas | ¿Cómo se reconoce? |
|---|---|---|---|
| **Palabras** | Dinámicas (con movimiento) | hola, chao, gracias, cachai | DTW sobre landmarks de manos — motor principal de este repo |
| **Letras** | Estáticas (manos) | letra_a, letra_e, letra_i, letra_o, letra_u | Modelo LSTM entrenado en [HandlyEstatico/](HandlyEstatico/) |
| **Expresiones** | Estáticas (rostro) | alegre, triste, enojado, sorprendido | Modelo LSTM entrenado en [HandlyEstatico/](HandlyEstatico/) |

**El objetivo final del proyecto es la app web**: una página donde eliges un
módulo, eliges una seña, practicas frente a tu cámara y recibes el resultado al
toque. Todo se sirve desde un único servidor (`servidor.py`) — esta guía está
pensada para llegar a eso lo más rápido posible.

> Si quieres entender el funcionamiento técnico interno (DTW, LSTM, protocolo
> WebSocket, etc.), revisa [FUNCIONAMIENTO.md](FUNCIONAMIENTO.md). Esta guía es
> solo para instalar y correr el proyecto.

---

## 1. Requisitos previos

| Herramienta | Versión recomendada | Para qué |
|---|---|---|
| [Python](https://www.python.org/downloads/) | 3.11.x | Servidor (`servidor.py`), motor DTW, MediaPipe |
| [Node.js + npm](https://nodejs.org/) | Node 24.x / npm 11.x | Compilar la interfaz web (`HandlyFrontend/`) |
| Cámara web | Cualquiera (integrada o USB) | Práctica de señas |

> **Windows:** si `python` no funciona en la terminal, prueba con `py`.

---

## 2. Instalación

Clona el repo y ubícate en la carpeta raíz del proyecto. Luego:

### 2.1. Backend (Python)

```bash
# 1. Crear y activar un entorno virtual (solo la primera vez)
python -m venv venv

# Activar en Windows (PowerShell o CMD)
venv\Scripts\activate

# Activar en macOS / Linux
source venv/bin/activate

# 2. Instalar dependencias
pip install -r requirements.txt
```

### 2.2. Frontend web (HandlyFrontend)

```bash
cd HandlyFrontend
npm install
npm run build
cd ..
```

`npm run build` genera `HandlyFrontend/dist/`, que es lo que `servidor.py` sirve
como página web. **Hay que repetir este paso cada vez que se modifique algo
dentro de `HandlyFrontend/src/`** (no es necesario si solo cambias archivos de
Python).

---

## 3. Correr la app web

Con el entorno virtual activado y el frontend ya compilado:

```bash
python servidor.py
```

Abre tu navegador en **http://127.0.0.1:8000** y listo: verás el menú con los
tres módulos (Palabras, Letras, Expresiones), podrás elegir una seña, dar
permiso a la cámara y practicar.

- El módulo **Palabras** evalúa tu seña en el servidor (Python), con la misma
  lógica que `practicar.py`.
- Los módulos **Letras** y **Expresiones** evalúan directamente en tu navegador
  con un modelo LSTM (TensorFlow.js), sin enviar video al servidor.

Para detener el servidor, presiona `Ctrl + C` en la terminal.

---

## 4. Otras formas de usar el proyecto (opcional)

Estas opciones son útiles si quieres **agregar nuevas señas dinámicas** o
practicar desde la terminal sin la interfaz web. No son necesarias para usar la
app web del paso 3.

### 4.1. Practicar desde la terminal (sin navegador)

```bash
python practicar.py
```

- Presiona `r` para grabar tu intento (50 frames).
- El resultado aparece en pantalla, ej. `Hola - 87%`.
- Presiona `q` para salir.

### 4.2. Agregar una nueva seña dinámica (módulo Palabras)

```bash
# 1. Grabar 2-3 repeticiones de la nueva seña con la cámara
python capturar_sena.py <nombre_de_la_seña>
# Presiona 'r' para grabar (cuenta regresiva de 3 s), 'q' para terminar.

# 2. Regenerar data/cache.pkl con los videos nuevos
python preparar_dataset.py
```

Después de esto, la nueva seña aparecerá automáticamente en `GET /signos` y
puede agregarse al módulo **Palabras** en
[HandlyFrontend/src/data/modulos.js](HandlyFrontend/src/data/modulos.js).

> Graba **al menos 2-3 repeticiones por seña**: el sistema las usa para calibrar
> automáticamente la nota de 0% a 100%. Con un solo video, la seña se reconoce
> pero no se puede calificar.

### 4.3. Reentrenar los modelos de Letras / Expresiones

Los modelos LSTM de señas estáticas (Letras y Expresiones) viven en
[HandlyEstatico/](HandlyEstatico/), que es un mini-proyecto independiente para
grabar datos, entrenar y exportar esos modelos. Revisa
[HandlyEstatico/README.md](HandlyEstatico/README.md) para los detalles — los
modelos ya entrenados que usa la web están en
`HandlyFrontend/public/tfjs_model/` y `tfjs_model_rostro/`.

---

## 5. Estructura del proyecto

```
├── servidor.py           ← App web (FastAPI): sirve HandlyFrontend/dist y el WS /ws
├── practicar.py           ← App de escritorio (OpenCV) para practicar Palabras
├── capturar_sena.py        ← Graba videos de referencia para nuevas señas dinámicas
├── preparar_dataset.py      ← Genera data/cache.pkl a partir de data/videos/
├── sign_recorder.py         ← Lógica de DTW, scoring y filtros anti-falso-positivo
├── webcam_manager.py        ← Visualización en la app de escritorio
├── requirements.txt
│
├── models/                  ← Representación de una seña (forma de mano + trayectoria)
├── utils/                   ← MediaPipe, extracción de landmarks, DTW
├── data/                     ← Videos de referencia y cache.pkl (módulo Palabras)
│
├── HandlyFrontend/           ← Interfaz web (React + Vite)
│   ├── src/                   ← Código fuente de la página
│   ├── public/tfjs_model*/    ← Modelos LSTM (Letras/Expresiones) en TensorFlow.js
│   └── dist/                   ← Build de producción (generado por `npm run build`)
│
├── HandlyEstatico/            ← Proyecto para entrenar los modelos de Letras/Expresiones
│
└── static/                    ← Frontend antiguo de prueba (reemplazado por HandlyFrontend)
```

---

## Referencias

- [Pham Chinh Huu, Le Quoc Khanh, Le Thanh Ha — Human Action Recognition Using Dynamic Time Warping and Voting Algorithm](https://www.researchgate.net/publication/290440452)
- [MediaPipe — Pose classification](https://google.github.io/mediapipe/solutions/pose_classification.html)
- Base original: https://www.sicara.ai/blog/sign-language-recognition-using-mediapipe
