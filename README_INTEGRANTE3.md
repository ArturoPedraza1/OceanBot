# OceanBot — Parte 3 (Interfaz, integración del modelo, respuestas, contexto y reinicio)

Esta entrega conecta los componentes de los integrantes 1 y 2 con una interfaz de
escritorio y un gestor de diálogo. No modifica el modelo ni las métricas.

## Archivos nuevos

| Ruta | Contenido |
|---|---|
| `oceanbot/dialogo.py` | `GestorDialogo`: reglas previas, integración con `ClasificadorIntenciones`, selección de subtema, contexto, aclaraciones y reinicio. |
| `oceanbot/respuestas_contexto.json` | Respuestas de seguimiento y definiciones tomadas de `diseno_conversacional.md`. Tienen prioridad sobre la respuesta genérica del subtema. **Revisar con el equipo el contenido científico antes de entregar.** |
| `interfaz_tkinter.py` | Ventana de chat con tema oceánico (degradado, olas, burbujas animadas, mensajes en burbuja y emoji): historial, campo de texto, botón «Enviar», botón «Nueva conversación», ejemplos y barra de estado. |
| `pruebas_dialogo.py` | Ejecuta los Casos A–E del diseño y verifica acciones y fragmentos de respuesta. |

## Ejecución

```bat
py -3 -m pip install -r requirements.txt
py -3 interfaz_tkinter.py
py -3 pruebas_dialogo.py
```

Tkinter viene incluido en Python para Windows. En Linux, si falta, instalar el
paquete del sistema `python3-tk`. Si el modelo no está disponible,
`pruebas_dialogo.py` usa un clasificador falso y lo indica en pantalla; la
interfaz sí requiere `modelo/clasificador_intenciones.joblib`.

## Cómo funciona

1. **Reglas antes del modelo.** Saludos, ayuda, despedida y «nueva conversación»
   se resuelven sin clasificar, como indica `README_PARTE2.md`.
2. **Clasificación.** Se llama a `ClasificadorIntenciones.predecir()`, que ya
   aplica los umbrales calibrados (`confianza` 0.31, `margen` 0.189) de
   `modelo/config_modelo.json`.
3. **Subtema.** Se puntúan las `palabras_clave` de `respuestas_detalladas.json`
   sobre el texto normalizado (sin tildes, plurales reducidos). El subtema
   «general» nunca gana un empate; si dos subtemas específicos empatan, se pide
   aclaración. Se añaden algunos sinónimos (`PISTAS_EXTRA`) sin tocar los JSON
   del equipo. Las variantes generales se rotan de forma determinista, no al azar.
4. **Contexto conversacional.** Se guardan la última intención, el último subtema
   y el referente activo (p. ej. «la zona abisal», «los microplásticos»). Las
   anáforas («ahí», «ellos», «sin luz») y las preguntas elípticas («¿cómo afectan
   a los peces?», «¿cómo podemos reducirlos?») se resuelven con ese referente.
   Si el modelo marca `fuera_de_dominio` pero hay referente y la pregunta es un
   seguimiento, se mantiene la intención del contexto.
5. **Aclaración.** Si el modelo marca `ambigua`, se ofrecen las dos intenciones
   más probables con sus descripciones del catálogo. Lo mismo ocurre si el modelo
   rechaza por baja confianza una pregunta formada solo con palabras genéricas
   (p. ej. «¿qué tan grande es?»), porque suele ser una pregunta elíptica. La
   respuesta del usuario se usa para desambiguar y se vuelve a responder la
   pregunta original.
6. **Fuera de dominio.** Si no hay contexto que lo resuelva, se usa el mensaje
   del Caso D del diseño.
7. **Reinicio.** Borra historial, intención, subtema, referente y aclaraciones
   pendientes. Después del reinicio, «¿Qué animales viven ahí?» pide el lugar.

## API del gestor

```python
from oceanbot.dialogo import GestorDialogo

gestor = GestorDialogo()
resultado = gestor.responder("¿Qué es la zona abisal?")
# {
#   "respuesta": "...", "accion": "respuesta", "intencion": "zonas_oceanicas",
#   "confianza": 0.97, "subtema": "abisal", "contexto_usado": False
# }
gestor.estado()   # intención, subtema, referente y número de turnos
gestor.reiniciar()
```

Valores posibles de `accion`: `respuesta`, `aclaracion`, `sin_referente`,
`fuera_dominio`, `saludo`, `ayuda`, `despedida`, `reinicio`, `vacio`,
`error_modelo`.

## Cómo ampliar el conocimiento

Hay tres niveles, de más fácil a más costoso:

1. **Más respuestas dentro de las 10 intenciones actuales (sin reentrenar).**
   Añadir entradas en `respuestas_detalladas.json`, dentro de la intención que
   corresponda, con esta forma:

   ```json
   "subtemas": {
     "nuevo_subtema": {
       "palabras_clave": ["palabra 1", "palabra 2"],
       "respuesta": "Texto revisado por el equipo."
     }
   }
   ```

   El gestor descubre los subtemas automáticamente al cargar el JSON. También
   se pueden añadir frases de seguimiento en `oceanbot/respuestas_contexto.json`.

2. **Temas nuevos (con reentrenamiento).** Si el tema no cabe en las 10
   intenciones: añadir la etiqueta a `catalogo_intenciones.json`, unas 20 frases
   de ejemplo a `entrenamiento.csv`, sus respuestas a `respuestas_detalladas.json`
   y ejecutar `py -3 entrenar.py`. Eso actualiza `modelo/clasificador_intenciones.joblib`
   y `modelo/config_modelo.json`. **No usar `prueba.csv` para ajustar.**

3. **Fuentes externas (RAG).** Cargar apuntes/PDF y buscar pasajes por similitud.
   Da más cobertura, pero añade dependencias y complejidad; no es necesario para
   esta entrega.

La pausa antes de responder se ajusta con `TIEMPO_PENSAMIENTO_MS` en
`interfaz_tkinter.py` (por defecto 1000 ms).

## Límites

- El modelo de 10 clases no distingue subtemas: la selección es reglada y puede
  fallar con reformulaciones inéditas. Las palabras clave son las que entregó
  el integrante 1; conviene revisarlas con el equipo.
- No se consultan datos en tiempo real ni se usa `prueba.csv` para ajustar reglas.
- Las respuestas de `respuestas_contexto.json` provienen del documento de diseño
  y deben validarse científicamente antes de la entrega final.
