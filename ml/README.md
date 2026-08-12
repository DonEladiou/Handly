# ml/

Laboratorio de Machine Learning de Handly. **No se despliega en producción.**

La app en runtime usa solo los artefactos exportados a `frontend/public/`.

| Subcarpeta | Qué hace | Requirements |
|---|---|---|
| [estatico/](estatico/) | Captura, entrena y testea LSTM de letras y expresiones | `estatico/requirements.txt` |
| [dinamico/](dinamico/) | Dataset DTW de palabras, capturas, servidor temporal del MVP | `dinamico/requirements.txt` |

Tras entrenar un modelo estático, exportarlo a TensorFlow.js y copiarlo a:

- `frontend/public/tfjs_model/` (manos / letras)
- `frontend/public/tfjs_model_rostro/` (expresiones)
