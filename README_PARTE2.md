# OceanBot — Parte 2 (Integrante 2): PLN, entrenamiento y evaluación

Entregado en esta parte: preprocesamiento, TF-IDF, dos clasificadores (Naive Bayes y Regresión logística), comparación, modelo guardado y notebook de experimentación.

## Ejecución
```
pip install -r requirements.txt
python entrenar.py                     # entrena, selecciona, evalúa y guarda el modelo
jupyter notebook OceanBot_Parte2_Experimentacion.ipynb
```

## Archivos nuevos
| Ruta | Contenido |
|---|---|
| `oceanbot/preprocesamiento.py` | Normalización, tokenización, limpieza, stopwords, reducción de plurales |
| `oceanbot/entrenamiento.py` | Representaciones TF-IDF, rejillas de búsqueda y métricas |
| `oceanbot/clasificador.py` | `ClasificadorIntenciones` para el chatbot (Integrante 3) |
| `entrenar.py` | Script reproducible de entrenamiento/evaluación |
| `validacion_fuera_dominio.csv` | 30 frases ajenas al mar (solo para calibrar el umbral de rechazo) |
| `modelo/` | `clasificador_intenciones.joblib` y `config_modelo.json` (umbrales, versiones, métricas) |
| `resultados/` | Resultados de validación cruzada, métricas, matrices de confusión, errores |

## Uso desde el chatbot
```python
from oceanbot.clasificador import ClasificadorIntenciones
clf = ClasificadorIntenciones()
r = clf.predecir("¿Por qué brillan algunas playas de noche?")
# r = {intencion, confianza, margen, fuera_de_dominio, ambigua, top3}
```
Los saludos y comandos como «nueva conversación» deben resolverse con reglas antes del clasificador. El subtema y las referencias («ahí», «ellos») los resuelve el gestor de diálogo con el contexto.

## Protocolo
Selección de modelo e hiperparámetros: validación cruzada 5×3 solo con `entrenamiento.csv`. Umbrales: validación (predicciones fuera de pliegue + `validacion_fuera_dominio.csv`). `prueba.csv`: una evaluación final, sin usarse para decidir nada.
