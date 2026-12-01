from __future__ import annotations

import sys

from oceanbot.dialogo import GestorDialogo
from oceanbot.preprocesamiento import normalizar

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass


class ClasificadorFalso:
    """Sustituto mínimo del clasificador para probar el gestor sin joblib."""

    REGLAS = (
        ("abisal", "zonas_oceanicas"),
        ("microplasticos", "contaminacion_marina"),
        ("microplásticos", "contaminacion_marina"),
        ("arrecifes", "ecosistemas_marinos"),
        ("coral", "ecosistemas_marinos"),
        ("marea", "mareas"),
        ("corriente", "corrientes_marinas"),
        ("tiburon", "animales_marinos"),
        ("tiburón", "animales_marinos"),
        ("animales", "animales_marinos"),
        ("reducir", "conservacion_marina"),
        ("proteger", "conservacion_marina"),
    )

    def predecir(self, texto: str) -> dict:
        norm = normalizar(texto)
        if "java" in norm or "programo" in norm:
            return self._resultado("caracteristicas_oceano", 0.12, fuera=True)
        if "grande" in norm and "oceano" not in norm:
            return self._resultado("caracteristicas_oceano", 0.45, ambigua=True)
        for pista, intencion in self.REGLAS:
            if normalizar(pista) in norm:
                return self._resultado(intencion, 0.88)
        return self._resultado("caracteristicas_oceano", 0.55)

    def _resultado(self, intencion, confianza, fuera=False, ambigua=False) -> dict:
        segunda = "animales_marinos" if intencion != "animales_marinos" else "zonas_oceanicas"
        return {
            "intencion": intencion,
            "confianza": confianza,
            "margen": 0.02 if ambigua else 0.4,
            "fuera_de_dominio": fuera,
            "ambigua": ambigua,
            "top3": [(intencion, confianza), (segunda, confianza - 0.02), ("mareas", 0.01)],
        }


# (mensaje del usuario, acción esperada, fragmento esperado en la respuesta)
CASOS = {
    "A — tres turnos relacionados": [
        ("¿Qué es la zona abisal?", "respuesta", "4,000"),
        ("¿Qué animales viven ahí?", "respuesta", "zona abisal"),
        ("¿Cómo sobreviven sin luz?", "respuesta", "materia orgánica"),
    ],
    "B — contaminación y seguimiento": [
        ("¿Qué son los microplásticos?", "respuesta", "partículas"),
        ("¿Cómo afectan a los peces?", "respuesta", "ingerirlos"),
        ("¿Cómo podemos reducirlos?", "respuesta", "Reducir plásticos"),
    ],
    "C — ambigüedad": [
        ("¿Qué tan grande es?", "aclaracion", "te refieres a"),
        ("Al océano Pacífico.", "respuesta", "Pacífico"),
    ],
    "D — fuera de dominio": [
        ("¿Cómo programo en Java?", "fuera_dominio", "guía de ciencias marinas"),
    ],
    "E — reinicio": [
        ("¿Qué son los arrecifes de coral?", "respuesta", "corales"),
        ("¿Qué animales viven ahí?", "respuesta", "arrecifes"),
        ("Nueva conversación.", "reinicio", "reiniciada"),
        ("¿Qué animales viven ahí?", "sin_referente", "qué lugar"),
    ],
}


def main() -> int:
    try:
        from oceanbot.clasificador import ClasificadorIntenciones

        gestor = GestorDialogo(ClasificadorIntenciones())
        print("Clasificador: modelo real (modelo/clasificador_intenciones.joblib)\n")
    except Exception as exc:
        gestor = GestorDialogo(ClasificadorFalso())
        print(f"Clasificador: falso para pruebas ({type(exc).__name__}: {exc})\n")

    fallos = 0
    for nombre, turnos in CASOS.items():
        print(f"=== Caso {nombre} ===")
        for usuario, accion_esperada, fragmento in turnos:
            resultado = gestor.responder(usuario)
            accion = resultado["accion"]
            respuesta = resultado["respuesta"]
            print(f"Usuario:  {usuario}")
            print(f"OceanBot: {respuesta}")
            print(
                f"          [{accion}"
                + (f" | {resultado['intencion']}" if resultado["intencion"] else "")
                + (f" | contexto: {gestor.estado()['referente']}" if resultado["contexto_usado"] else "")
                + "]\n"
            )
            if accion != accion_esperada or normalizar(fragmento) not in normalizar(respuesta):
                fallos += 1
                print(f"  FALLO: se esperaba '{accion_esperada}' y el texto '{fragmento}'\n")

    if fallos:
        print(f"{fallos} comprobación(es) fallida(s).")
        return 1
    print("Todas las conversaciones de prueba pasaron.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
