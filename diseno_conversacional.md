# OceanBot — Diseño conversacional y documentación del dataset

## Dominio y propósito
OceanBot simula un guía virtual de un museo de ciencias marinas. Su alcance abarca diez intenciones: características del océano, zonas oceánicas, animales marinos, ecosistemas marinos, mareas, corrientes marinas, bioluminiscencia, adaptaciones marinas, contaminación marina y conservación marina. No pretende responder preguntas generales ajenas al mar ni consultar datos en tiempo real.

## Diseño de los datos
El archivo `entrenamiento.csv` contiene ejemplos de texto y su etiqueta de intención; `prueba.csv` se reserva exclusivamente para la evaluación final. Las etiquetas se describen en `catalogo_intenciones.json`. Las respuestas se encuentran en `respuestas.json` y `respuestas_detalladas.json`.

Los ejemplos se redactaron como preguntas posibles de visitantes y se organizaron según la necesidad comunicativa predominante. Antes de entrenar, el equipo debe revisar la naturalidad, diversidad y pertinencia de cada ejemplo, comprobar que no existan duplicados semánticos triviales y registrar las fuentes consultadas para las afirmaciones científicas. El conjunto de prueba no debe utilizarse para ajustar el modelo ni seleccionar hiperparámetros.

## Reglas conversacionales propuestas
1. Clasificar la intención mediante el modelo supervisado entrenado por el equipo.
2. Seleccionar una respuesta específica del subtema cuando haya evidencia suficiente; no responder solo con una definición genérica de la intención.
3. Guardar el tema o referente activo de la conversación (por ejemplo, «zona abisal», «microplásticos», «arrecifes»).
4. Resolver expresiones anafóricas como «ahí», «ellos» o «eso» utilizando el referente activo, cuando sea inequívoco.
5. Solicitar aclaración si el referente es ambiguo o la confianza en la intención no es suficiente. El umbral debe determinarse con datos de validación, no con el conjunto de prueba.
6. Informar cuando la consulta esté fuera del dominio.
7. Al reiniciar, borrar historial y referente activo.

## Conversaciones de prueba esperadas (no son evidencia de funcionamiento implementado)

### Caso A — Tres turnos relacionados
Usuario: ¿Qué es la zona abisal?
OceanBot: Es una región oceánica situada aproximadamente entre 4,000 y 6,000 metros de profundidad, donde no llega la luz solar.
Usuario: ¿Qué animales viven ahí?
OceanBot: En la zona abisal viven algunos peces especializados, crustáceos y pepinos de mar.
Usuario: ¿Cómo sobreviven sin luz?
OceanBot: Muchos aprovechan materia orgánica que desciende desde aguas superiores o se alimentan de otros organismos; algunos producen luz mediante bioluminiscencia.
Contexto requerido: «ahí» y «sin luz» se refieren a la zona abisal.

### Caso B — Contaminación y seguimiento
Usuario: ¿Qué son los microplásticos?
OceanBot: Son partículas de plástico de menos de cinco milímetros.
Usuario: ¿Cómo afectan a los peces?
OceanBot: Los peces pueden ingerirlos; sus efectos dependen de la exposición y las características de las partículas.
Usuario: ¿Cómo podemos reducirlos?
OceanBot: Reducir plásticos innecesarios y gestionar adecuadamente los residuos ayuda a evitar su llegada al mar.
Contexto requerido: «los» se refiere a los microplásticos.

### Caso C — Ambigüedad
Usuario: ¿Qué tan grande es?
OceanBot: ¿Te refieres a un animal marino o a la extensión de un océano?
Usuario: Al océano Pacífico.
OceanBot: El Pacífico es el océano más extenso del planeta.

### Caso D — Fuera de dominio
Usuario: ¿Cómo programo en Java?
OceanBot: Soy un guía de ciencias marinas; puedo ayudarte con preguntas sobre océanos, ecosistemas y vida marina.

### Caso E — Reinicio
Usuario: ¿Qué son los arrecifes de coral?
OceanBot: Son ecosistemas construidos por corales que albergan gran diversidad de organismos.
Usuario: ¿Qué animales viven ahí?
OceanBot: En los arrecifes viven peces, crustáceos, moluscos y otros organismos.
Usuario: Nueva conversación.
OceanBot: Conversación reiniciada. ¿Qué te gustaría aprender del océano?
Usuario: ¿Qué animales viven ahí?
OceanBot: ¿A qué lugar o ecosistema marino te refieres?

## Casos que debe probar el equipo
- Reformulaciones de preguntas presentes en entrenamiento.
- Preguntas válidas inéditas.
- Seguimiento de tres turnos relacionados.
- Preguntas ambiguas y aclaraciones.
- Preguntas fuera del dominio.
- Reinicio de contexto.

## Límites de esta entrega
Los ejemplos de conversación son diseños esperados, no pruebas de un chatbot ya integrado. El integrante responsable de la interfaz y del gestor de diálogo debe implementar las reglas de contexto, selección de subtemas y aclaraciones. El equipo debe revisar los contenidos científicos antes de la entrega final.
