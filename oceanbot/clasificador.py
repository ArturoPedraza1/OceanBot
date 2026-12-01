"""Uso del clasificador de intenciones entrenado (inferencia).

Interfaz pensada para el Integrante 3 (gestor de dialogo / interfaz):

    from oceanbot.clasificador import ClasificadorIntenciones
    clf = ClasificadorIntenciones()          # carga modelo/clasificador_intenciones.joblib
    r = clf.predecir("¿Por qué brillan algunas playas de noche?")
    r["intencion"], r["confianza"], r["fuera_de_dominio"], r["top3"]
"""
import json
from pathlib import Path

import joblib
import numpy as np

from .preprocesamiento import preprocesar_tokens  # noqa: F401  (necesario al deserializar)

RAIZ = Path(__file__).resolve().parent.parent
RUTA_MODELO = RAIZ / "modelo" / "clasificador_intenciones.joblib"
RUTA_CONFIG = RAIZ / "modelo" / "config_modelo.json"


class ClasificadorIntenciones:
    def __init__(self, ruta_modelo=RUTA_MODELO, ruta_config=RUTA_CONFIG):
        self.pipeline = joblib.load(ruta_modelo)
        with open(ruta_config, encoding="utf-8") as f:
            self.config = json.load(f)
        self.umbral_confianza = self.config["umbral_confianza"]
        self.umbral_margen = self.config["umbral_margen"]

    def predecir(self, texto: str) -> dict:
        """Devuelve la intencion mas probable y senales de confianza.

        - confianza: probabilidad de la intencion ganadora.
        - margen: diferencia entre la 1a y la 2a probabilidad.
        - fuera_de_dominio: True si la confianza es menor que el umbral
          calibrado con datos de validacion (no con el conjunto de prueba).
        - ambigua: True si el margen entre las dos primeras es pequeno
          (el gestor de dialogo puede pedir una aclaracion).
        """
        probas = self.pipeline.predict_proba([texto])[0]
        orden = np.argsort(probas)[::-1]
        clases = self.pipeline.classes_
        confianza = float(probas[orden[0]])
        margen = float(probas[orden[0]] - probas[orden[1]])
        return {
            "intencion": str(clases[orden[0]]),
            "confianza": confianza,
            "margen": margen,
            "fuera_de_dominio": confianza < self.umbral_confianza,
            "ambigua": (confianza >= self.umbral_confianza) and margen < self.umbral_margen,
            "top3": [(str(clases[i]), float(probas[i])) for i in orden[:3]],
        }
