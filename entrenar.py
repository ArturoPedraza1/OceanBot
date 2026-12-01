"""Entrenamiento, seleccion y evaluacion de los clasificadores de intenciones.

Uso:  python entrenar.py
Salidas: modelo/clasificador_intenciones.joblib, modelo/config_modelo.json,
         resultados/*.csv|json|png
Protocolo:
  * Seleccion de modelo e hiperparametros: validacion cruzada estratificada
    5x3 SOLO sobre entrenamiento.csv.
  * Umbrales de confianza: predicciones fuera de pliegue (entrenamiento) +
    validacion_fuera_dominio.csv. No se usa prueba.csv.
  * prueba.csv: una unica evaluacion final, despues de fijar todo lo anterior.
"""
import json
import platform
import warnings
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.metrics import (ConfusionMatrixDisplay, classification_report,
                             confusion_matrix)
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from oceanbot.entrenamiento import (RAIZ, SEMILLA, cargar_csv, construir_busquedas,
                                    metricas, nombre_representacion)

warnings.filterwarnings("ignore")
RES = RAIZ / "resultados"
MOD = RAIZ / "modelo"
RES.mkdir(exist_ok=True)
MOD.mkdir(exist_ok=True)

# ---------------------------------------------------------------- datos
train = cargar_csv("entrenamiento.csv")
test = cargar_csv("prueba.csv")
ood = cargar_csv("validacion_fuera_dominio.csv")
assert not train.texto.str.lower().duplicated().any(), "duplicados en entrenamiento"
assert not (set(train.texto.str.lower()) & set(test.texto.str.lower())), "fuga train/test"
X, y = train.texto, train.intencion
Xt, yt = test.texto, test.intencion
clases = sorted(y.unique())

# ------------------------------------- 1) comparacion por validacion cruzada
busquedas = construir_busquedas()
resumen, cv_tablas, ajustados = [], [], {}
for nombre, gs in busquedas.items():
    gs.fit(X, y)
    ajustados[nombre] = gs
    i = gs.best_index_
    r = gs.cv_results_
    resumen.append({"modelo": nombre,
                    "representacion": nombre_representacion(gs.best_params_["rep"]),
                    "hiperparametro": {k: v for k, v in gs.best_params_.items() if k != "rep"},
                    "cv_f1_macro_media": r["mean_test_score"][i],
                    "cv_f1_macro_desv": r["std_test_score"][i]})
    t = pd.DataFrame({"modelo": nombre,
                      "representacion": [nombre_representacion(p["rep"]) for p in r["params"]],
                      "hiperparametro": [str({k: v for k, v in p.items() if k != "rep"})
                                         for p in r["params"]],
                      "f1_macro_media": r["mean_test_score"],
                      "f1_macro_desv": r["std_test_score"]})
    cv_tablas.append(t)
pd.concat(cv_tablas).sort_values(["modelo", "f1_macro_media"], ascending=[True, False]) \
  .to_csv(RES / "cv_resultados.csv", index=False, encoding="utf-8-sig")

resumen_df = pd.DataFrame(resumen)
# Seleccion SOLO con validacion cruzada (nunca con la prueba)
elegido = resumen_df.sort_values("cv_f1_macro_media", ascending=False).iloc[0]["modelo"]
modelo = ajustados[elegido].best_estimator_
print(resumen_df.to_string(index=False))
print("Modelo seleccionado (por CV):", elegido)

# -------------------- 2) umbrales de confianza (validacion, sin usar prueba)
skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEMILLA)
oof = cross_val_predict(clone(modelo), X, y, cv=skf, method="predict_proba")
cls_modelo = np.array(sorted(y.unique()))
oof_pred = cls_modelo[oof.argmax(1)]
oof_conf = oof.max(1)
oof_sorted = np.sort(oof, axis=1)
oof_margen = oof_sorted[:, -1] - oof_sorted[:, -2]
ood_conf = modelo.predict_proba(ood.texto).max(1)

mejor = None
for u in np.round(np.arange(0.10, 0.80, 0.01), 2):
    acepta_in = (oof_conf >= u).mean()          # dominio aceptado
    rechaza_ood = (ood_conf < u).mean()          # fuera de dominio rechazado
    bal = (acepta_in + rechaza_ood) / 2
    if mejor is None or bal > mejor[0]:
        mejor = (bal, u, acepta_in, rechaza_ood)
umbral = float(mejor[1])
acierto_sobre_umbral = float((oof_pred[oof_conf >= umbral] == y[oof_conf >= umbral]).mean())
# umbral de margen: percentil 20 del margen de las predicciones CORRECTAS aceptadas
ok = (oof_pred == y.values) & (oof_conf >= umbral)
umbral_margen = float(np.round(np.percentile(oof_margen[ok], 10), 3))
calibracion = {"umbral_confianza": umbral,
               "dominio_aceptado_oof": float(mejor[2]),
               "fuera_dominio_rechazado": float(mejor[3]),
               "balanced_acc_umbral": float(mejor[0]),
               "accuracy_oof_sobre_umbral": acierto_sobre_umbral,
               "umbral_margen": umbral_margen,
               "n_validacion_fuera_dominio": int(len(ood))}
print("Calibracion:", calibracion)
pd.DataFrame({"conf": np.r_[oof_conf, ood_conf],
              "tipo": ["dominio (OOF)"] * len(oof_conf) + ["fuera de dominio"] * len(ood_conf),
              "correcta": list(oof_pred == y.values) + [np.nan] * len(ood_conf)}) \
  .to_csv(RES / "confianza_validacion.csv", index=False)

# ------------------------------- 3) evaluacion final, UNA vez, en prueba.csv
final, errores = {}, {}
fig, axes = plt.subplots(1, 2, figsize=(17, 7.5))
for ax, (nombre, gs) in zip(axes, ajustados.items()):
    pred = gs.best_estimator_.predict(Xt)
    final[nombre] = metricas(yt, pred)
    cm = confusion_matrix(yt, pred, labels=clases)
    ConfusionMatrixDisplay(cm, display_labels=clases).plot(
        ax=ax, xticks_rotation=60, colorbar=False, cmap="Blues")
    ax.set_title(f"{nombre}\naccuracy={final[nombre]['accuracy']:.3f}  "
                 f"F1 macro={final[nombre]['f1_macro']:.3f}")
    pd.DataFrame(classification_report(yt, pred, output_dict=True, zero_division=0)) \
      .T.to_csv(RES / f"reporte_clasificacion_{'nb' if 'Bayes' in nombre else 'lr'}.csv",
                encoding="utf-8-sig")
    pr = gs.best_estimator_.predict_proba(Xt)
    errores[nombre] = pd.DataFrame({"texto": Xt, "real": yt, "predicha": pred,
                                    "confianza": pr.max(1)})[pred != yt.values]
plt.tight_layout()
plt.savefig(RES / "matrices_confusion_prueba.png", dpi=130)
plt.close()
for nombre, df in errores.items():
    df.to_csv(RES / f"errores_prueba_{'nb' if 'Bayes' in nombre else 'lr'}.csv",
              index=False, encoding="utf-8-sig")
print(pd.DataFrame(final).T.round(3))

# --------------------------------------------------------- 4) guardar modelo
joblib.dump(modelo, MOD / "clasificador_intenciones.joblib")
config = {"modelo": elegido,
          "representacion": nombre_representacion(modelo.named_steps["rep"]),
          "hiperparametros": ajustados[elegido].best_params_ and
                             {k: v for k, v in ajustados[elegido].best_params_.items() if k != "rep"},
          "clases": list(cls_modelo),
          "umbral_confianza": umbral, "umbral_margen": umbral_margen,
          "calibracion": calibracion,
          "cv_resumen": resumen_df.assign(hiperparametro=resumen_df.hiperparametro.astype(str)).to_dict("records"),
          "metricas_prueba": final,
          "entrenado_con": {"archivo": "entrenamiento.csv", "n": int(len(train))},
          "versiones": {"python": platform.python_version(), "scikit-learn": sklearn.__version__,
                        "numpy": np.__version__, "pandas": pd.__version__}}
with open(MOD / "config_modelo.json", "w", encoding="utf-8") as f:
    json.dump(config, f, ensure_ascii=False, indent=2, default=str)
print("Modelo guardado en", MOD)
