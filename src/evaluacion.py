"""Carga de fotos, cross validation por bloques y comparación de los modelos.

Reglas (ver docs/diseno.md y docs/arquitectura.md):
- CV de 4 vueltas sobre cv1..cv4: un bloque valida, los otros 3 entrenan. El test 2023-2026 no se toca.
- El early stopping NO mira el bloque de validación: usa un 15% de las fechas de corte del train
  (todas las fotos de una misma semana van juntas, para no partir semanas correlacionadas).
- Pesos por clase calculados con el train de cada vuelta.
- Varias semillas por configuración; se reporta el AUC de cada vuelta (promedio de semillas) y
  el AUC del ensamble (promedio de probabilidades entre semillas).
"""
import os
import time

import numpy as np
import pandas as pd
from PIL import Image
from sklearn.metrics import roc_auc_score

BLOQUES_CV = ["cv1_2006-2009", "cv2_2010-2013", "cv3_2014-2017", "cv4_2018-2022"]


# ---------------------------------------------------------------- datos

def cargar_fotos(manifest: pd.DataFrame, raiz: str, bloques=BLOQUES_CV):
    """Lee los PNG del manifest y devuelve X (n, alto, ancho, canales) en [0, 1], y (n,) y el manifest filtrado.

    Sirve para los tres datasets: 12-4 b/n (64x72x1), 6-2 b/n (64x36x1) y color (64x72x3).
    Se invierte la imagen: tinta = 1, fondo = 0 (como Jiang et al.). Así el relleno con ceros del
    padding "same" se ve como fondo y no como una vela pegada al borde. No cambia la información.
    """
    m = manifest[manifest["bloque"].isin(bloques)].reset_index(drop=True)
    X = np.stack([np.asarray(Image.open(os.path.join(raiz, a)), dtype=np.float32) for a in m["archivo"]])
    X = 1.0 - X / 255.0
    if X.ndim == 3:            # escala de grises: agregar el canal
        X = X[..., None]
    return X, m["etiqueta"].to_numpy(np.float32), m


def revisar_dataset(meta: pd.DataFrame, n_empresas: int, referencia: pd.DataFrame = None) -> list:
    """Problemas que invalidan la comparación (lista vacía = está bien). Con `referencia`, además exige
    las mismas fotos (empresa y fecha) y las mismas etiquetas: es lo que hace comparable color con b/n."""
    problemas = []
    if meta["ticker"].nunique() != n_empresas:
        problemas.append(f"tiene {meta['ticker'].nunique()} empresas en lugar de {n_empresas} (¿falló la descarga de Yahoo?)")
    if referencia is not None:
        clave = ["ticker", "fecha_corte", "etiqueta"]
        comunes = len(meta[clave].merge(referencia[clave], on=clave))
        if not (comunes == len(meta) == len(referencia)):
            problemas.append(f"solo {comunes} fotos coinciden con las {len(referencia)} del dataset de referencia")
    return problemas


def _separar_parada(meta_train: pd.DataFrame, frac: float, semilla: int):
    """Índices (dentro del train) para entrenar y para el early stopping, agrupando por fecha de corte."""
    fechas = meta_train["fecha_corte"].unique()
    rng = np.random.default_rng(semilla)
    parada = set(rng.choice(fechas, size=max(1, int(round(frac * len(fechas)))), replace=False))
    es_parada = meta_train["fecha_corte"].isin(parada).to_numpy()
    return np.where(~es_parada)[0], np.where(es_parada)[0]


def _pesos_clase(y):
    p = y.mean()
    return {0: 0.5 / (1 - p), 1: 0.5 / p}


# ---------------------------------------------------------------- entrenamiento

def entrenar_una_vez(construir, X_tr, y_tr, X_es, y_es, semilla: int, cfg: dict):
    """Entrena un modelo y devuelve (modelo, épocas efectivas)."""
    from tensorflow import keras

    keras.utils.set_random_seed(semilla)
    keras.backend.clear_session()
    modelo = construir()
    modelo.compile(optimizer=keras.optimizers.Adam(cfg["lr"]), loss="binary_crossentropy",
                   metrics=[keras.metrics.AUC(name="auc")])
    parada = keras.callbacks.EarlyStopping(monitor="val_auc", mode="max", patience=cfg["paciencia"],
                                           restore_best_weights=True)
    hist = modelo.fit(X_tr, y_tr, validation_data=(X_es, y_es), epochs=cfg["epocas_max"],
                      batch_size=cfg["batch"], class_weight=_pesos_clase(y_tr),
                      callbacks=[parada], verbose=0)
    mejor = int(np.argmax(hist.history["val_auc"])) + 1
    return modelo, mejor


def cv_por_bloques(nombre: str, construir, X, y, meta, cfg: dict, mezclar_etiquetas: bool = False):
    """Corre las 4 vueltas x semillas. Devuelve un DataFrame con una fila por (vuelta, semilla)
    y un dict {vuelta: probabilidades del ensamble} para comparar modelos foto por foto."""
    filas, ensambles = [], {}
    for bloque_val in BLOQUES_CV:
        es_val = (meta["bloque"] == bloque_val).to_numpy()
        idx_tr_total, idx_val = np.where(~es_val)[0], np.where(es_val)[0]
        y_tr_total = y[idx_tr_total].copy()
        if mezclar_etiquetas:      # control de leakage: el AUC tiene que dar ~0,5
            y_tr_total = np.random.default_rng(0).permutation(y_tr_total)
        probs = []
        for semilla in cfg["semillas"]:
            i_tr, i_es = _separar_parada(meta.iloc[idx_tr_total], cfg["frac_parada"], semilla)
            t0 = time.time()
            modelo, epocas = entrenar_una_vez(
                construir, X[idx_tr_total][i_tr], y_tr_total[i_tr],
                X[idx_tr_total][i_es], y_tr_total[i_es], semilla, cfg)
            p = modelo.predict(X[idx_val], batch_size=512, verbose=0).ravel()
            probs.append(p)
            filas.append({"modelo": nombre, "vuelta": bloque_val, "semilla": semilla,
                          "auc": roc_auc_score(y[idx_val], p), "epocas": epocas,
                          "parametros": modelo.count_params(), "segundos": round(time.time() - t0, 1)})
        ensambles[bloque_val] = np.mean(probs, axis=0)
    return pd.DataFrame(filas), ensambles


# ---------------------------------------------------------------- resumen y decisión

def auc_ensamble(ensambles: dict, y, meta) -> pd.Series:
    return pd.Series({b: roc_auc_score(y[(meta["bloque"] == b).to_numpy()], p) for b, p in ensambles.items()})


def resumir(resultados: pd.DataFrame, ensambles_por_modelo: dict, y, meta) -> pd.DataFrame:
    """Una fila por modelo: AUC medio entre vueltas, su desvío, AUC del ensamble y costo."""
    por_vuelta = resultados.groupby(["modelo", "vuelta"])["auc"].mean().unstack()
    t = pd.DataFrame({
        "auc_medio": por_vuelta.mean(axis=1),
        "auc_desvio_vueltas": por_vuelta.std(axis=1),
        "auc_desvio_semillas": resultados.groupby(["modelo", "vuelta"])["auc"].std().groupby("modelo").mean(),
        "auc_ensamble": pd.Series({k: auc_ensamble(v, y, meta).mean() for k, v in ensambles_por_modelo.items()}),
        "parametros": resultados.groupby("modelo")["parametros"].first(),
        "epocas_medias": resultados.groupby("modelo")["epocas"].mean(),
        "segundos_medios": resultados.groupby("modelo")["segundos"].mean(),
    })
    t = pd.concat([t, por_vuelta.add_prefix("auc_")], axis=1)
    return t.sort_values("auc_medio", ascending=False)


def diferencias_pareadas(resultados: pd.DataFrame, referencia: str) -> pd.DataFrame:
    """AUC de cada modelo menos el de la referencia, vuelta por vuelta (mismas fotos de validación)."""
    por_vuelta = resultados.groupby(["modelo", "vuelta"])["auc"].mean().unstack()
    dif = por_vuelta.sub(por_vuelta.loc[referencia], axis=1)
    t = pd.DataFrame({"dif_media": dif.mean(axis=1),
                      "error_estandar": dif.std(axis=1) / np.sqrt(dif.shape[1]),
                      "vueltas_que_gana": (dif > 0).sum(axis=1)}).drop(index=referencia)
    # Regla de decisión (docs/arquitectura.md): el modelo gana solo si supera a la referencia
    # por más de un error estándar; si no, se queda la referencia.
    t["gana_claramente"] = t["dif_media"] > t["error_estandar"]
    return t


def elegir_kernel(resultados: pd.DataFrame) -> str:
    """El 3x3 (menos pesos) es la referencia; el 5x5, si se corrió, se elige solo si gana claramente."""
    if "propia_5x5" not in set(resultados["modelo"]):
        return "propia_3x3"
    gana = diferencias_pareadas(resultados, referencia="propia_3x3").loc["propia_5x5", "gana_claramente"]
    return "propia_5x5" if gana else "propia_3x3"
