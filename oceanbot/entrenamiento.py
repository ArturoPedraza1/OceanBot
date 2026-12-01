"""Funciones compartidas por entrenar.py y el notebook de experimentacion."""
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score)
from sklearn.model_selection import GridSearchCV, RepeatedStratifiedKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline

from .preprocesamiento import normalizar, preprocesar

RAIZ = Path(__file__).resolve().parent.parent
SEMILLA = 42
TOKEN_PATRON = r"[a-zñ0-9]+"


def cargar_csv(nombre):
    return pd.read_csv(RAIZ / nombre, encoding="utf-8-sig")


def _tfidf_palabras():
    return TfidfVectorizer(preprocessor=preprocesar, token_pattern=TOKEN_PATRON,
                           ngram_range=(1, 2), sublinear_tf=True)


def _tfidf_caracteres():
    # n-gramas de caracteres sobre el texto preprocesado: dan robustez ante
    # palabras no vistas (variantes morfologicas, errores leves de escritura).
    return TfidfVectorizer(preprocessor=preprocesar, analyzer="char_wb",
                           ngram_range=(2, 5), sublinear_tf=True)


def representaciones():
    """Alternativas de representacion TF-IDF evaluadas con validacion cruzada."""
    return {
        "palabras (1-2 gramas)": _tfidf_palabras(),
        "caracteres (2-5 gramas)": _tfidf_caracteres(),
        "palabras + caracteres": FeatureUnion([("p", _tfidf_palabras()),
                                               ("c", _tfidf_caracteres())]),
    }


def construir_busquedas():
    """GridSearchCV para los dos algoritmos con el MISMO protocolo experimental."""
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=SEMILLA)
    reps_nb = list(representaciones().values())   # objetos independientes por modelo
    reps_lr = list(representaciones().values())
    modelos = {
        "Naive Bayes (Multinomial)": (
            Pipeline([("rep", reps_nb[0]), ("clf", MultinomialNB())]),
            {"rep": reps_nb, "clf__alpha": [0.05, 0.1, 0.3, 0.5, 1.0]},
        ),
        "Regresión logística": (
            Pipeline([("rep", reps_lr[0]),
                      ("clf", LogisticRegression(max_iter=3000, random_state=SEMILLA))]),
            {"rep": reps_lr, "clf__C": [1, 3, 10, 30, 100]},
        ),
    }
    return {n: GridSearchCV(p, g, cv=cv, scoring="f1_macro", n_jobs=1, refit=True,
                            return_train_score=False)
            for n, (p, g) in modelos.items()}


def metricas(y_real, y_pred):
    return {
        "accuracy": accuracy_score(y_real, y_pred),
        "precision_macro": precision_score(y_real, y_pred, average="macro", zero_division=0),
        "recall_macro": recall_score(y_real, y_pred, average="macro", zero_division=0),
        "f1_macro": f1_score(y_real, y_pred, average="macro", zero_division=0),
    }


def nombre_representacion(rep):
    if isinstance(rep, FeatureUnion):
        return "palabras + caracteres"
    return ("caracteres (2-5 gramas)" if rep.analyzer == "char_wb"
            else "palabras (1-2 gramas)")
