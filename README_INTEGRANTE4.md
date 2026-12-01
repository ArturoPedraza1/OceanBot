# OceanBot — Parte 4 Evaluación y Pruebas Experimentales

El integrante 4 se encargó de la experimentación, validación, cálculo de métricas, análisis de errores y pruebas funcionales del proyecto **OceanBot**.

## 1. Evaluación de Clasificación (Métricas)

Se evaluaron los dos modelos supervisados (Naive Bayes y Regresión Logística) utilizando el conjunto de prueba independiente (`prueba.csv`), el cual contiene 50 ejemplos no vistos durante el entrenamiento.

| Métrica | Naive Bayes | Regresión Logística |
| :--- | :--- | :--- |
| **Accuracy** | 0.820 | **0.880** |
| **Precision (Macro)** | 0.859 | **0.890** |
| **Recall (Macro)** | 0.820 | **0.880** |
| **F1-Score (Macro)** | 0.824 | **0.879** |

**Conclusión:** La Regresión Logística es el modelo seleccionado para producción debido a su superioridad en todas las métricas, especialmente en la reducción de falsos positivos para la clase `caracteristicas_oceano`.

## 2. Matrices de Confusión
Las matrices generadas se encuentran en la carpeta `resultados/`:
*   `matrices_confusion_prueba.png` (Imagen comparativa de ambos modelos).
*   `reporte_clasificacion_lr.csv`
*   `reporte_clasificacion_nb.csv`

## 3. Análisis de Errores de Clasificación
Se identificaron y analizaron los siguientes errores sobre el conjunto de prueba:

1.  **Confusión por vocabulario compartido:** *"¿Cómo se llaman las capas del océano?"* (Real: `zonas_oceanicas`, Predicho: `caracteristicas_oceano`). El modelo le dio demasiado peso a la palabra "océano" ignorando el contexto de "capas".
2.  **Falta de representatividad:** *"¿A qué se debe que el agua se retire de la costa?"* (Real: `mareas`, Predicho: `corrientes_marinas`). Al no usar la palabra "marea", el modelo se confundió con conceptos de corrientes de agua.
3.  **Términos fuera de vocabulario (OOV):** *"¿Qué significa surgencia oceánica?"* (Real: `corrientes_marinas`). La palabra "surgencia" no estaba en el dataset, por lo que TF-IDF no pudo asociarla correctamente.

## 4. Pruebas Funcionales del Chatbot
Se desarrolló el script `pruebas_funcionales.py` para validar la integración del modelo con el gestor de diálogo (`dialogo.py`).

| Caso | Escenario | Resultado Obtenido | Estatus |
| :--- | :--- | :--- | :--- |
| A | Contexto (3 turnos) | El bot recordó la "zona abisal" al preguntar por su fauna. | Éxito |
| B | Anáforas ("los") | El bot entendió que "los" refería a microplásticos. | Éxito |
| C | Ambigüedad | Pidió aclaración: "¿Te refieres a adaptaciones o características?" | Éxito |
| D | Fuera de dominio | Rechazó la pregunta sobre Java. | Éxito |
| E | Reinicio | Tras borrar contexto, pidió un nuevo referente. | Éxito |

### Cómo ejecutar las pruebas
Desde la raíz del proyecto (con el entorno virtual activado), ejecutar:
```bash
python pruebas_funcionales.py