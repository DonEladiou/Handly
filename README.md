# Handly

Aplicación web para practicar **Lengua de Señas Chilena (LSCh)** frente a la cámara y recibir feedback inmediato.

La validación gestual corre **en el navegador** (MediaPipe + TensorFlow.js). El video de la cámara **no se envía** a ningún servidor de IA. El catálogo de módulos y lecciones vive en **Supabase** (PostgreSQL + Storage).

| Módulo (slug) | Tipo de seña | Cómo se evalúa en runtime |
|---|---|---|
| `letras` | Estáticas (manos) | LSTM en TensorFlow.js (`public/tfjs_model/`) |
| `expresiones` | Estáticas (rostro) | LSTM en TensorFlow.js (`public/tfjs_model_rostro/`) |
| `palabras` | Dinámicas (movimiento) | DTW; el MVP aún puede usar el WebSocket de `ml/dinamico/servidor.py` |

Hoy el menú se arma desde la base: si solo está sembrado el módulo `letras`, la UI muestra solo Vocales.

---

## Arquitectura actual

```
Navegador (frontend/)
  ├── React + Vite          UI, rutas /modulo/:slug/:sena
  ├── MediaPipe             21 puntos de la mano / landmarks de rostro
  ├── TensorFlow.js         clasifica coordenadas (no imágenes crudas)
  └── cliente Supabase      lee modules + lessons; muestra media_url

Supabase
  ├── Auth                  (aún no conectado a la UI)
  ├── Postgres              modules, lessons, users, user_progress, …
  └── Storage               videos/imágenes de referencia (bucket lesson-media)

ml/                         solo laboratorio (no es el backend de la app)
  ├── estatico/             entrenar LSTM y exportar a frontend/public/tfjs_model*
  └── dinamico/             capturas DTW + servidor Python temporal (palabras)
```

Flujo de una práctica:

1. El usuario abre `#/modulo/letras/letra_a` (HashRouter).
2. `useCatalogo` pide a Supabase el módulo `letras` y sus `lessons`.
3. La lección `letra_a` trae título, descripción, `sign_type`, `modality` y `media_url`.
4. `CuadroReferencia` muestra el ejemplo (Storage si hay URL; si no, `/videos/{slug}` local).
5. MediaPipe extrae landmarks; el LSTM busca la clase **`slug`** en `clases.json`.

No hay un backend FastAPI de producto. La carpeta `backend/` está vacía / reservada. El `servidor.py` de `ml/dinamico/` es **solo** para el scoring temporal de palabras, no para el catálogo ni para cuentas.

```
Handly/
├── frontend/          App (UI + IA en el cliente + cliente Supabase)
├── backend/           Reservada; persistencia actual = Supabase
├── ml/estatico/       Entrenamiento LSTM
├── ml/dinamico/       Dataset DTW + WS temporal de palabras
└── README.md          Este documento
```

---

## Correr en local

Requisitos: Node.js (el `package.json` del frontend pide 24.x), cámara web. Python 3.11 solo si entrenas modelos o usas el WS de palabras.

```bash
cd frontend
npm install
npm run dev
```

Abre la URL que imprime Vite (normalmente `http://localhost:5173`). Las rutas son con hash: `#/`, `#/modulo/letras`, `#/modulo/letras/letra_a`.

Variables en `frontend/.env.local` (no se sube al git):

```env
VITE_SUPABASE_URL=https://xxxx.supabase.co
VITE_SUPABASE_ANON_KEY=eyJ...   # o publishable key
```

Plantilla: `frontend/.env.example`.

### Palabras (opcional, MVP)

Letras y expresiones se evalúan en el navegador. Palabras aún pueden ir por WebSocket:

```bash
cd frontend && npm run build
cd ../ml/dinamico
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python preparar_dataset.py    # si no existe data/cache.pkl
python servidor.py            # http://127.0.0.1:8000
```

---

## Catálogo: URL, slugs y modelo

Una sola vista sirve cualquier lección. Los segmentos de la URL son **slugs**, no los `id` numéricos de Postgres:

| URL | `modules.slug` | `lessons.slug` |
|---|---|---|
| `#/modulo/letras/letra_a` | `letras` | `letra_a` |

El **slug de la lección** debe coincidir con lo que sabe la IA:

| `sign_type` | `modality` | El `slug` debe existir en |
|---|---|---|
| `estatica` | `manos` | `frontend/public/tfjs_model/clases.json` |
| `estatica` | `rostro` | `frontend/public/tfjs_model_rostro/clases.json` |
| `dinamica` | `manos` | `frontend/public/maestras_json/{slug}.json` |

`title`, `description`, `media_url` y `reward_points` son de UI/gamificación; **no** entrenan al modelo. Inventar `letra_f` en la BD sin reentrenar hace que la práctica falle (`clases.indexOf` = -1).

Código: `frontend/src/services/catalogo.js` mapea filas de Supabase al shape que usan las vistas (`id` = slug, `tipo` = `sign_type`, `media` = `media_url` o fallback `/videos/...`).

---

## Cómo añadir un módulo o una seña

No hace falta un endpoint FastAPI ni editar React. Se inserta en Supabase (SQL Editor) con las funciones `crear_modulo` / `crear_leccion`. Instálalas **una vez** con `CREATE OR REPLACE FUNCTION` y **Run**. Cada contenido nuevo es un `SELECT ...('{json}'::jsonb)`.

### Crear módulo

```sql
SELECT public.crear_modulo('{
  "slug": "letras",
  "title": "Vocales",
  "description": "Practica el alfabeto dactilológico de la LSCh.",
  "display_order": 1,
  "is_available": true
}'::jsonb);
```

### Crear lección (ejemplo: vocal en Storage)

1. Sube el archivo al bucket público `lesson-media`, p. ej. `modulos/modulo_letras/letra_a.jpg`.
2. El `slug` debe estar en `clases.json` (manos).
3. Run:

```sql
SELECT public.crear_leccion('{
  "module_slug": "letras",
  "slug": "letra_a",
  "title": "Letra A",
  "description": "Forma un puño cerrado con el pulgar al costado.",
  "sign_type": "estatica",
  "modality": "manos",
  "media_url": "https://TU_PROYECTO.supabase.co/storage/v1/object/public/lesson-media/modulos/modulo_letras/letra_a.jpg",
  "display_order": 1,
  "reward_points": 10
}'::jsonb);
```

Si `media_url` es `null`, el frontend usa `/videos/{slug}.jpg` (estática + manos) o `.mp4` (el resto).

Orden recomendado para una seña **nueva para el modelo**:

1. Capturar y entrenar / generar plantilla DTW (`ml/`).
2. Exportar a `frontend/public/tfjs_model*` o `maestras_json/{slug}.json`.
3. Subir el video o imagen de referencia a Storage.
4. `crear_leccion` con el mismo `slug`, `sign_type` y `modality`.

---

## Machine Learning (offline)

No se despliega. Los artefactos que usa la app están en `frontend/public/`.

**Estáticas** (`ml/estatico/`): guía de captura y entrenamiento en [ml/estatico/README.md](ml/estatico/README.md).

```bash
cd ml/estatico
python recolector_datos.py
python entrenar_modelo.py --modalidad manos   # o rostro
python testear_modelo.py
```

Luego exportar a TensorFlow.js y copiar a `frontend/public/tfjs_model/` o `tfjs_model_rostro/`.

**Dinámicas** (`ml/dinamico/`):

```bash
cd ml/dinamico
python capturar_sena.py <nombre_de_la_seña>
python preparar_dataset.py
```

El `nombre_de_la_seña` debe ser el mismo `slug` que usarás en `crear_leccion`.

---

## RLS (catálogo)

Mientras no hay login en la UI, `modules` y `lessons` se leen con la anon key (`SELECT` para `anon` y `authenticated`). `users` y `user_progress` no deben ser públicos. Cuando exista Auth, se quita `anon` del catálogo.

---

## Referencias

- [Pham et al. — Human Action Recognition Using DTW](https://www.researchgate.net/publication/290440452)
- [MediaPipe — Pose classification](https://google.github.io/mediapipe/solutions/pose_classification.html)
