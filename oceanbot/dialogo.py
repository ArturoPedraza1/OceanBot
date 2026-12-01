"""Gestor de diálogo de OceanBot (Integrante 3).

Conecta la interfaz con el clasificador de la Parte 2 y con las respuestas de
la Parte 1. Responsabilidades:

1. Resolver por reglas los saludos, la ayuda, la despedida y el reinicio
   ANTES de llamar al clasificador (ver README_PARTE2.md).
2. Elegir explícitamente un subtema dentro de la intención predicha, usando
   palabras clave (ver GUIA_RESPUESTAS.txt).
3. Mantener el contexto conversacional: tema/referente activo y resolución de
   anáforas («ahí», «ellos», «sin luz»).
4. Pedir aclaración cuando el modelo duda o cuando no hay referente.
5. Informar cuando la consulta está fuera del dominio.

Uso:

    from oceanbot.dialogo import GestorDialogo
    gestor = GestorDialogo()
    resultado = gestor.responder("¿Qué es la zona abisal?")
    print(resultado["respuesta"], resultado["intencion"])
"""

from __future__ import annotations

import json
from pathlib import Path

from .preprocesamiento import normalizar, reducir_plural, tokenizar

RAIZ = Path(__file__).resolve().parent.parent
RUTA_RESPUESTAS = RAIZ / "respuestas_detalladas.json"
RUTA_CATALOGO = RAIZ / "catalogo_intenciones.json"
RUTA_CONTEXTUAL = RAIZ / "oceanbot" / "respuestas_contexto.json"

MENSAJE_INICIAL = (
    "¡Hola! Soy OceanBot, tu guía en el museo de ciencias marinas. "
    "Puedo hablarte de océanos, zonas marinas, animales, ecosistemas, "
    "mareas, corrientes, conservación y más. Escribe «ayuda» si quieres ver los temas."
)
MENSAJE_REINICIO = "Conversación reiniciada. ¿Qué te gustaría aprender del océano?"
MENSAJE_FUERA_DOMINIO = (
    "Soy un guía de ciencias marinas; puedo ayudarte con preguntas sobre "
    "océanos, ecosistemas y vida marina."
)
MENSAJE_SIN_REFERENTE = "¿A qué lugar o ecosistema marino te refieres?"
MENSAJE_VACIO = "Escribe una pregunta sobre el océano y te ayudaré."

FRASES_REINICIO = (
    "nueva conversacion",
    "reiniciar conversacion",
    "reinicia la conversacion",
    "reiniciar chat",
    "nuevo chat",
    "empezar de nuevo",
    "comenzar de nuevo",
    "borrar historial",
    "limpiar conversacion",
)
REINICIOS_EXACTOS = ("reiniciar", "reinicia", "reset", "resetear")

SALUDOS = ("hola", "buenas", "saludos", "hey", "hi", "buenos", "quetal")
DESPEDIDAS = ("adios", "hasta luego", "hasta pronto", "nos vemos", "gracias")
AYUDA = ("ayuda", "ayudame", "temas", "funciona", "puedes")

# Expresiones que delatan un seguimiento y requieren el referente activo.
ANAFORAS = (
    "ahi", "alli", "aqui", "alla", "eso", "esa", "ese", "ellos", "ellas",
    "anterior", "anteriormente", "mismo", "ese lugar", "esa zona",
    "ese ecosistema", "de eso", "sobre eso", "de ellos", "a ellos",
    "sin luz", "en ese fondo",
)

# Preguntas elípticas: el sujeto se sobreentiende («¿cómo afectan a los peces?»,
# «¿cómo podemos reducirlos?»). Solo cuentan si no se nombra otro tema.
ELIPSIS = (
    "afectan", "afecta", "sobreviven", "sobrevivir", "reducirlos", "reducirlas",
    "reducen", "comen", "viven", "llegan", "producen", "podemos", "se puede",
    "ademas", "entonces", "sus", "su",
)

# Orden importa: «sin luz» debe resolverse como supervivencia antes que como animales.
TIPOS_SEGUIMIENTO = (
    ("definicion", ("qué son", "que son", "qué es", "que es", "definicion", "significa")),
    ("supervivencia", ("sobreviven", "sobrevivir", "sin luz", "alimento", "comen", "viven sin")),
    ("efectos", ("afectan", "afecta", "dañan", "danian", "perjudican", "efectos", "consecuencias")),
    ("reduccion", ("reducir", "reducimos", "evitar", "solucion", "cuidar", "podemos")),
    ("extension", ("grande", "extension", "tamaño", "mide", "superficie")),
    ("animales", ("animales", "viven", "fauna", "especies", "hay")),
)

# Palabras sin contenido de dominio: una pregunta formada solo con ellas
# («¿qué tan grande es?») no puede rechazarse sin antes pedir una aclaración.
PALABRAS_GENERICAS = frozenset("""
que cual cuales como cuando donde quanto cuanto cuanta cuantos cuantas
tan tanto grande grandes pequeno pequena pequeño pequeña alto largo ancho
es son era hay hace tiene esta este eso esto aquí ahi y o u a al de del
la el los las un una unos unas en con sin sobre para por se su sus lo
muy mas más tanto poco mucho muchos quien quienes
""".split())

# Sinónimos de uso frecuente que las palabras_clave del JSON no cubren.
# Se suman a la puntuación del subtema; no modifican los archivos del equipo.
PISTAS_EXTRA = {
    ("mareas", "causas"): ("forman", "forman las mareas", "por que ocurren", "causa"),
    ("caracteristicas_oceano", "salinidad"): ("por que el mar es salado", "por que es salado"),
    ("bioluminiscencia", "mecanismo"): ("como brillan", "por que brillan"),
}

# Pistas para desambiguar entre intenciones cuando el modelo marca «ambigua».
PISTAS_ACLARACION = {
    "caracteristicas_oceano": ("oceano", "pacifico", "atlantico", "indico", "artico", "sal", "profundidad", "superficie"),
    "zonas_oceanicas": ("zona", "abisal", "hadal", "pelagica", "profundidad", "capas"),
    "animales_marinos": ("animal", "ballena", "delfin", "tiburon", "pez", "pulpo", "tortuga", "medusa"),
    "ecosistemas_marinos": ("ecosistema", "arrecife", "coral", "manglar", "pradera"),
    "mareas": ("marea", "luna", "pleamar", "bajamar"),
    "corrientes_marinas": ("corriente", "golfo", "viento", "surgencia"),
    "bioluminiscencia": ("luz", "brillan", "bioluminiscencia", "destellos"),
    "adaptaciones_marinas": ("adaptacion", "sobreviven", "camuflaje", "presion", "frio"),
    "contaminacion_marina": ("contaminacion", "plastico", "petroleo", "derrame", "basura"),
    "conservacion_marina": ("conservar", "cuidar", "proteger", "protegidas", "pesca"),
}


def _coincide(texto_normalizado: str, tokens: set[str], frase: str) -> bool:
    """Busca una frase (varias palabras) o una palabra completa (una palabra)."""
    frase = normalizar(frase)
    if " " in frase:
        return frase in texto_normalizado
    return frase in tokens


def _sin_articulos(texto: str) -> str:
    norm = normalizar(texto)
    for articulo in ("los ", "las ", "el ", "la "):
        if norm.startswith(articulo):
            return norm[len(articulo):]
    return norm


class GestorDialogo:
    """Gestor de diálogo con memoria del último tema y del referente activo."""

    def __init__(self, clasificador=None):
        if clasificador is None:
            # Importación diferida: permite inyectar un clasificador de prueba
            # sin necesidad de tener el modelo cargado.
            from .clasificador import ClasificadorIntenciones

            clasificador = ClasificadorIntenciones()
        self.clasificador = clasificador

        with open(RUTA_RESPUESTAS, encoding="utf-8") as f:
            self.respuestas = json.load(f)
        with open(RUTA_CATALOGO, encoding="utf-8") as f:
            catalogo = json.load(f)
        with open(RUTA_CONTEXTUAL, encoding="utf-8") as f:
            self.respuestas_contexto = json.load(f)

        self.descripciones = {item["etiqueta"]: item["descripcion"] for item in catalogo}
        self.temas_por_intencion = {item["etiqueta"]: item["temas"] for item in catalogo}
        # Temas y palabras clave del catálogo: si aparecen en la pregunta, esta
        # nombra un tema explícitamente y no es una pregunta elíptica.
        self.temas_conocidos = [
            normalizar(texto)
            for temas in self.temas_por_intencion.values()
            for texto in temas
        ]
        for datos in self.respuestas.values():
            for subtema in datos.get("subtemas", {}).values():
                self.temas_conocidos.extend(
                    normalizar(palabra) for palabra in subtema["palabras_clave"]
                )
        self.reiniciar()

    # ------------------------------------------------------------------ estado

    def reiniciar(self) -> dict:
        """Borra historial, intención, subtema y referente activo."""
        self.historial: list[dict] = []
        self.intencion_actual: str | None = None
        self.subtema_actual: str | None = None
        self.referente: str | None = None
        self.pendiente: dict | None = None
        self.contador_variantes: dict[str, int] = {}
        return self._resultado(MENSAJE_REINICIO, "reinicio")

    def estado(self) -> dict:
        """Datos para la barra de estado de la interfaz."""
        return {
            "intencion": self.intencion_actual,
            "subtema": self.subtema_actual,
            "referente": self.referente,
            "turnos": len(self.historial),
        }

    # --------------------------------------------------------------- interfaz

    def responder(self, texto: str) -> dict:
        """Procesa un mensaje del usuario y devuelve la respuesta del bot.

        El diccionario devuelto contiene: respuesta, accion, intencion,
        confianza, subtema, contexto_usado y, si aplica, opciones.
        """
        texto = (texto or "").strip()
        if not texto:
            return self._resultado(MENSAJE_VACIO, "vacio")

        norm = normalizar(texto)
        tokens = set(tokenizar(norm))
        resultado = self._decidir(texto, norm, tokens)

        # El reinicio ya borró el historial; no volvemos a llenarlo.
        if resultado["accion"] != "reinicio":
            self.historial.append({
                "usuario": texto,
                "bot": resultado["respuesta"],
                "accion": resultado["accion"],
            })
        return resultado

    def _resultado(self, respuesta: str, accion: str, **extra) -> dict:
        base = {
            "respuesta": respuesta,
            "accion": accion,
            "intencion": None,
            "confianza": None,
            "subtema": None,
            "contexto_usado": False,
        }
        base.update(extra)
        return base

    # ----------------------------------------------------------------- reglas

    def _decidir(self, texto: str, norm: str, tokens: set[str]) -> dict:
        if any(frase in norm for frase in FRASES_REINICIO) or norm in REINICIOS_EXACTOS:
            return self.reiniciar()

        if any(_coincide(norm, tokens, palabra) for palabra in DESPEDIDAS):
            return self._resultado(
                "¡Hasta luego! Vuelve cuando quieras seguir explorando el océano.", "despedida"
            )

        if any(_coincide(norm, tokens, palabra) for palabra in SALUDOS):
            return self._resultado(MENSAJE_INICIAL, "saludo")

        if any(_coincide(norm, tokens, palabra) for palabra in AYUDA):
            temas = ", ".join(self.descripciones.values())
            return self._resultado(
                f"Puedo ayudarte con estos temas: {temas}. "
                "También puedes responder «ahí», «ellos» o pedir «nueva conversación».",
                "ayuda",
            )

        if self.pendiente is not None:
            aclarado = self._resolver_aclaracion(texto, norm, tokens)
            if aclarado is not None:
                return aclarado
            # La respuesta no aclaró nada: se descarta la pregunta pendiente
            # para no quedar atrapado en un bucle de aclaraciones.
            self.pendiente = None

        try:
            prediccion = self.clasificador.predecir(texto)
        except Exception as exc:  # fallo del modelo, no de la interfaz
            return self._resultado(
                "Ahora mismo no puedo consultar el modelo de clasificación. "
                f"Inténtalo de nuevo ({type(exc).__name__}).",
                "error_modelo",
            )
        return self._responder_prediccion(texto, prediccion)

    # ------------------------------------------------------------- clasificado

    def _responder_prediccion(
        self,
        texto: str,
        prediccion: dict,
        *,
        referente_forzado: str | None = None,
        intencion_forzada: str | None = None,
    ) -> dict:
        texto_de_trabajo = texto
        intencion = intencion_forzada or prediccion["intencion"]
        confianza = prediccion.get("confianza")
        norm = normalizar(texto_de_trabajo)
        tokens = set(tokenizar(norm))

        anfora = any(_coincide(norm, tokens, frase) for frase in ANAFORAS)
        tema_explicito = any(tema in norm for tema in self.temas_conocidos)
        elipsis = (
            bool(self.referente)
            and not tema_explicito
            and any(_coincide(norm, tokens, frase) for frase in ELIPSIS)
        )
        es_seguimiento = (
            anfora
            or elipsis
            or referente_forzado is not None
            or norm.startswith("y ")
        )
        referente = referente_forzado or (self.referente if es_seguimiento else None)

        if es_seguimiento and not referente:
            return self._resultado(MENSAJE_SIN_REFERENTE, "sin_referente")

        if prediccion.get("fuera_de_dominio") and not intencion_forzada:
            if es_seguimiento and self.intencion_actual:
                # La pregunta es un seguimiento («¿y ahí qué hay?»): el modelo
                # no reconoce el tema aislado, pero el contexto sí lo resuelve.
                intencion = self.intencion_actual
            elif self._es_generica(tokens) and len(prediccion.get("top3", [])) >= 2:
                # El modelo duda entre varias intenciones y la pregunta no
                # nombra nada ajeno al dominio: mejor preguntar que rechazar.
                return self._pedir_aclaracion_intencion(texto_de_trabajo, prediccion)
            else:
                return self._resultado(MENSAJE_FUERA_DOMINIO, "fuera_dominio", confianza=confianza)

        if prediccion.get("ambigua") and not intencion_forzada:
            if es_seguimiento and self.intencion_actual in [
                intencion_candidata for intencion_candidata, _ in prediccion.get("top3", [])
            ]:
                intencion = self.intencion_actual
            else:
                return self._pedir_aclaracion_intencion(texto_de_trabajo, prediccion)

        resultado_subtema = self._elegir_subtema(intencion, texto_de_trabajo)
        if resultado_subtema is None:
            subtema = None
        elif isinstance(resultado_subtema, tuple):
            # Desempate pendiente entre dos subtemas de la misma intención.
            _subtema, candidatos = resultado_subtema
            return self._pedir_aclaracion_subtema(texto_de_trabajo, intencion, candidatos)
        else:
            subtema = resultado_subtema

        referente_texto = self._referente_desde_texto(texto_de_trabajo, intencion)
        referente_contexto = referente or (None if es_seguimiento else referente_texto)
        respuesta = self._respuesta_contextual(referente_contexto, self._tipo_seguimiento(norm))
        if respuesta is None:
            respuesta = self._respuesta_por_subtema(intencion, subtema)
            if referente and es_seguimiento:
                bajo = respuesta.lower()
                if bajo.startswith("en el océano "):
                    respuesta = f"En {referente}, {respuesta[len('en el océano '):]}"
                elif not bajo.startswith(("en ", "sobre ")):
                    respuesta = f"Sobre {referente}: {respuesta[0].lower()}{respuesta[1:]}"

        if not es_seguimiento:
            referente = referente_texto or referente

        self.intencion_actual = intencion
        self.subtema_actual = subtema
        if referente:
            self.referente = referente
        self.pendiente = None

        return self._resultado(
            respuesta,
            "respuesta",
            intencion=intencion,
            confianza=confianza,
            subtema=subtema,
            contexto_usado=bool(es_seguimiento and self.referente),
        )

    # ---------------------------------------------------------------- respuestas

    def _respuesta_por_subtema(self, intencion: str, subtema: str | None) -> str:
        datos = self.respuestas.get(intencion, {})
        if subtema and subtema in datos.get("subtemas", {}):
            return datos["subtemas"][subtema]["respuesta"]
        variantes = datos.get("variantes_generales") or [
            "Puedo explicarte ese tema con más detalle si me dices qué te interesa."
        ]
        indice = self.contador_variantes.get(intencion, 0)
        self.contador_variantes[intencion] = indice + 1
        return variantes[indice % len(variantes)]

    def _elegir_subtema(self, intencion: str, texto: str):
        """Devuelve el nombre del subtema con más coincidencias.

        Si dos subtemas empatan, devuelve una tupla ``(None, candidatos)`` para
        que se pida aclaración. Devuelve None si no hay evidencia de subtema.
        """
        norm = normalizar(texto)
        tokens = {reducir_plural(t) for t in tokenizar(norm)}
        subtemas = self.respuestas.get(intencion, {}).get("subtemas", {})
        puntajes: dict[str, int] = {}
        for nombre, datos in subtemas.items():
            puntaje = 0
            pistas = list(datos["palabras_clave"]) + list(PISTAS_EXTRA.get((intencion, nombre), ()))
            for palabra_clave in pistas:
                clave = normalizar(palabra_clave)
                if not clave:
                    continue
                if " " in clave:
                    if clave in norm:
                        puntaje += 2 + clave.count(" ")
                elif reducir_plural(clave) in tokens:
                    puntaje += 1
            if puntaje:
                puntajes[nombre] = puntaje
        if not puntajes:
            return None
        maxima = max(puntajes.values())
        ganadores = [nombre for nombre, puntos in puntajes.items() if puntos == maxima]
        if len(ganadores) > 1:
            # «general» es una respuesta de respaldo: nunca gana un empate
            # contra un subtema específico.
            especificos = [nombre for nombre in ganadores if nombre != "general"]
            if len(especificos) == 1:
                return especificos[0]
            return None, (especificos or ganadores)
        return ganadores[0]

    @staticmethod
    def _es_generica(tokens: set[str]) -> bool:
        """True si la pregunta solo contiene palabras sin contenido de dominio."""
        return bool(tokens) and all(token in PALABRAS_GENERICAS for token in tokens)

    def _tipo_seguimiento(self, norm: str) -> str | None:
        tokens = set(tokenizar(norm))
        for tipo, pistas in TIPOS_SEGUIMIENTO:
            if any(_coincide(norm, tokens, pista) for pista in pistas):
                return tipo
        return None

    def _respuesta_contextual(self, referente: str | None, tipo: str | None) -> str | None:
        if not referente or not tipo:
            return None
        clave = _sin_articulos(referente)
        entrada = self.respuestas_contexto.get(clave)
        if entrada is None:
            for clave_conocida, valor in self.respuestas_contexto.items():
                if clave_conocida != "_nota" and clave in clave_conocida:
                    entrada = valor
                    break
        if not isinstance(entrada, dict):
            return None
        if tipo in entrada:
            return entrada[tipo]
        for clave_respuesta, valor in entrada.items():
            if clave_respuesta != "_nota" and (clave_respuesta in tipo or tipo in clave_respuesta):
                return valor
        return None

    def _referente_desde_texto(self, texto: str, intencion: str) -> str | None:
        norm = normalizar(texto)
        for tema in self.temas_por_intencion.get(intencion, []):
            if normalizar(tema) in norm:
                return tema
        if "pacifico" in norm:
            return "el océano Pacífico"
        if "atlantico" in norm:
            return "el océano Atlántico"
        tokens = set(tokenizar(norm))
        mejor = ""
        for datos in self.respuestas.get(intencion, {}).get("subtemas", {}).values():
            for palabra_clave in datos["palabras_clave"]:
                clave = normalizar(palabra_clave)
                if len(clave) > len(mejor) and _coincide(norm, tokens, clave):
                    mejor = palabra_clave
        return mejor or None

    # -------------------------------------------------------------- aclaración

    def _pedir_aclaracion_intencion(self, texto: str, prediccion: dict) -> dict:
        opciones = prediccion.get("top3", [])[:2]
        etiquetas = [
            self.descripciones.get(intencion, intencion) for intencion, _ in opciones
        ]
        self.pendiente = {
            "tipo": "intencion",
            "texto": texto,
            "opciones": [intencion for intencion, _ in opciones],
        }
        if len(etiquetas) < 2:
            return self._resultado(
                "¿Puedes reformular la pregunta para entender mejor a qué te refieres?",
                "aclaracion",
            )
        return self._resultado(
            f"¿Te refieres a {etiquetas[0]} o a {etiquetas[1]}?",
            "aclaracion",
            opciones=etiquetas,
        )

    def _pedir_aclaracion_subtema(self, texto: str, intencion: str, candidatos: list[str]) -> dict:
        self.pendiente = {
            "tipo": "subtema",
            "texto": texto,
            "intencion": intencion,
            "opciones": candidatos,
        }
        etiquetas = [nombre.replace("_", " ") for nombre in candidatos[:2]]
        return self._resultado(
            f"¿Te refieres a {etiquetas[0]} o a {etiquetas[1]}?",
            "aclaracion",
            opciones=etiquetas,
        )

    def _resolver_aclaracion(self, texto: str, norm: str, tokens: set[str]) -> dict | None:
        pendiente = self.pendiente
        if pendiente is None:
            return None

        if pendiente["tipo"] == "subtema":
            elegido = self._elegir_subtema(pendiente["intencion"], texto)
            if isinstance(elegido, str) and elegido in pendiente["opciones"]:
                self.pendiente = None
                respuesta = self._respuesta_por_subtema(pendiente["intencion"], elegido)
                return self._resultado(
                    respuesta, "respuesta", intencion=pendiente["intencion"], subtema=elegido
                )
            self.pendiente = None
            respuesta = self._respuesta_por_subtema(pendiente["intencion"], None)
            return self._resultado(respuesta, "respuesta", intencion=pendiente["intencion"])

        votos: dict[str, int] = {}
        for intencion in pendiente["opciones"]:
            pistas = PISTAS_ACLARACION.get(intencion, ())
            puntos = sum(1 for pista in pistas if _coincide(norm, tokens, pista))
            if puntos:
                votos[intencion] = puntos
        if not votos:
            return None  # no se pudo resolver: se vuelve a clasificar normalmente

        elegida = max(votos, key=votos.get)
        referente = self._referente_desde_texto(texto, elegida)
        self.pendiente = None
        prediccion = {
            "intencion": elegida,
            "confianza": None,
            "fuera_de_dominio": False,
            "ambigua": False,
        }
        return self._responder_prediccion(
            f"{pendiente['texto']} {texto}",
            prediccion,
            referente_forzado=referente,
            intencion_forzada=elegida,
        )
