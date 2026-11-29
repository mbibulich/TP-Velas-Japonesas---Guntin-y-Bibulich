"""Carga de fotos, cross validation por bloques y comparación de los modelos.

Reglas (ver docs/diseno.md y docs/arquitectura.md):
- CV de 4 vueltas sobre cv1..cv4: un bloque valida, los otros 3 entrenan. El test 2023-2026 no se toca.
- Sin early stopping: cada modelo se entrena siempre `epocas` épocas. Después de cada época se guardan la
  pérdida de train, la pérdida y el AUC de validación, para ver dónde se separan las curvas. La cantidad
  de épocas para el modelo final se elige con esa curva promedio (mejor AUC medio de validación).
- Sin pesos por clase (configurable con `pesos_por_clase` para probarlo más adelante).
- Varias semillas por configuración; se reporta el AUC de cada vuelta (promedio de semillas) y el del
  ensamble (promedio de probabilidades entre semillas).
- Decisión de "comprar": probabilidad >= `corte` (0,7, fijado antes de correr). Se informa cuántas fotos lo
  superan y su precisión, contra la proporción de 1 del bloque.
"""
import os
import time

import numpy as np
import pandas as pd
from PIL import Image
from sklearn.metrics import log_loss, roc_auc_score

BLOQUES_CV = ["cv1_2006-2009", "cv2_2010-2013", "cv3_2014-2017", "cv4_2018-2022"]


# ---------------------------------------------------------------- datos

def cargar_fotos(manifest: pd.DataFrame, raiz: str, bloques=BLOQUES_CV):
    """Lee los PNG del manifest y devuelve X (n, alto, ancho, canales) en [0, 1], y (n,) y el manifest filtrado.

    Sirve para los tres datasets: 12-4 b/n (64x72x1), 6-2 b/n (64x36x1) y color (64x72x3).
    Se divide por 255 (los PNG van de 0 a 255) y se invierte: tinta = 1, fondo = 0 (como Jiang et al.).
    Así el relleno con ceros del padding "same" se ve como fondo y no como una vela pegada al borde.
    No cambia el dibujo ni la información: es la misma foto con los valores al revés.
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


def _pesos_clase(y):
    p = y.mean()
    return {0: 0.5 / (1 - p), 1: 0.5 / p}


# ---------------------------------------------------------------- entrenamiento

def entrenar_una_vez(construir, X_tr, y_tr, X_val, semilla: int, cfg: dict):
    """Entrena `cfg['epocas']` épocas, sin early stopping. Devuelve (modelo, probabilidades de validación
    por época [épocas x fotos], pérdida de train por época)."""
    from tensorflow import keras

    keras.backend.clear_session()               # antes de la semilla: limpiar la sesión puede borrarla
    keras.utils.set_random_seed(semilla)
    modelo = construir()
    modelo.compile(optimizer=keras.optimizers.Adam(cfg["lr"]), loss="binary_crossentropy")
    probs_por_epoca, perdida_train = [], []

    class GuardarEpoca(keras.callbacks.Callback):
        def on_epoch_end(self, epoch, logs=None):
            probs_por_epoca.append(self.model.predict(X_val, batch_size=512, verbose=0).ravel())
            perdida_train.append(logs["loss"])

    modelo.fit(X_tr, y_tr, epochs=cfg["epocas"], batch_size=cfg["batch"],
               class_weight=_pesos_clase(y_tr) if cfg.get("pesos_por_clase", False) else None,
               callbacks=[GuardarEpoca()], verbose=0)
    return modelo, np.array(probs_por_epoca), np.array(perdida_train)


def cv_por_bloques(nombre: str, construir, X, y, meta, cfg: dict, mezclar_etiquetas: bool = False):
    """Corre las 4 vueltas x semillas. Devuelve:
    - curvas: una fila por (vuelta, semilla, época) con perdida_train, perdida_val y auc_val
    - probs: {(vuelta, semilla): probabilidades de validación por época}
    - info: cantidad de parámetros y segundos por entrenamiento"""
    filas, probs, segundos, parametros = [], {}, [], None
    for bloque_val in BLOQUES_CV:
        es_val = (meta["bloque"] == bloque_val).to_numpy()
        idx_tr, idx_val = np.where(~es_val)[0], np.where(es_val)[0]
        y_val = y[idx_val]
        for semilla in cfg["semillas"]:
            y_tr = y[idx_tr]
            if mezclar_etiquetas:      # control de leakage: otra mezcla por semilla; en promedio, AUC ~0,5
                y_tr = np.random.default_rng(semilla).permutation(y_tr)
            t0 = time.time()
            modelo, P, perdida_tr = entrenar_una_vez(construir, X[idx_tr], y_tr, X[idx_val], semilla, cfg)
            segundos.append(time.time() - t0)
            hechos, total = len(segundos), len(BLOQUES_CV) * len(cfg["semillas"])
            print(f"    {nombre}: {hechos}/{total} entrenamientos ({bloque_val}, semilla {semilla}, {segundos[-1]:.0f} s)"
                  f" · faltan ~{np.mean(segundos) * (total - hechos) / 60:.0f} min", flush=True)
            parametros = modelo.count_params()
            probs[(bloque_val, semilla)] = P
            for e in range(len(P)):
                filas.append({"modelo": nombre, "vuelta": bloque_val, "semilla": semilla, "epoca": e + 1,
                              "perdida_train": perdida_tr[e],
                              "perdida_val": log_loss(y_val, np.clip(P[e], 1e-7, 1 - 1e-7), labels=[0, 1]),
                              "auc_val": roc_auc_score(y_val, P[e])})
    info = {"parametros": parametros, "segundos_medios": round(float(np.mean(segundos)), 1)}
    return pd.DataFrame(filas), probs, info


# ---------------------------------------------------------------- épocas y resultados

def curva_media(curvas: pd.DataFrame) -> pd.DataFrame:
    """Promedio por época (entre vueltas y semillas) de las pérdidas y del AUC de validación."""
    return curvas.groupby("epoca")[["perdida_train", "perdida_val", "auc_val"]].mean()


def elegir_epocas(curvas: pd.DataFrame) -> int:
    """Época con el mejor AUC medio de validación: donde la curva de validación deja de mejorar,
    antes de que train y validación se separen. Se usa para el modelo final (nunca se mira el test)."""
    return int(curva_media(curvas)["auc_val"].idxmax())


def resultados_en_epoca(nombre: str, probs: dict, y, meta, epoca: int, corte: float, info: dict):
    """Métricas de cada (vuelta, semilla) en la época elegida, y el ensamble por vuelta."""
    filas, ensambles = [], {}
    for bloque_val in BLOQUES_CV:
        y_val = y[(meta["bloque"] == bloque_val).to_numpy()]
        p_sem = []
        for (b, semilla), P in probs.items():
            if b != bloque_val:
                continue
            p = P[epoca - 1]
            p_sem.append(p)
            compra = p >= corte
            filas.append({"modelo": nombre, "vuelta": bloque_val, "semilla": semilla, "epoca": epoca,
                          "auc": roc_auc_score(y_val, p), "tasa_1": y_val.mean(),
                          "compras": int(compra.sum()),
                          "precision_compras": y_val[compra].mean() if compra.any() else np.nan,
                          "parametros": info["parametros"], "segundos": info["segundos_medios"]})
        ensambles[bloque_val] = np.mean(p_sem, axis=0)
    return pd.DataFrame(filas), ensambles


# ---------------------------------------------------------------- resumen y comparación

def auc_ensamble(ensambles: dict, y, meta) -> pd.Series:
    return pd.Series({b: roc_auc_score(y[(meta["bloque"] == b).to_numpy()], p) for b, p in ensambles.items()})


def resumir(resultados: pd.DataFrame, ensambles_por_modelo: dict, y, meta) -> pd.DataFrame:
    """Una fila por modelo: AUC medio entre vueltas, sus desvíos, AUC del ensamble, compras con el corte
    y su precisión contra la proporción de 1, y costo."""
    g = resultados.groupby("modelo")
    por_vuelta = resultados.groupby(["modelo", "vuelta"])["auc"].mean().unstack()
    t = pd.DataFrame({
        "auc_medio": por_vuelta.mean(axis=1),
        "auc_desvio_vueltas": por_vuelta.std(axis=1),
        "auc_desvio_semillas": resultados.groupby(["modelo", "vuelta"])["auc"].std().groupby("modelo").mean(),
        "auc_ensamble": pd.Series({k: auc_ensamble(v, y, meta).mean() for k, v in ensambles_por_modelo.items()}, dtype=float),
        "epoca": g["epoca"].first(),
        "compras_por_vuelta": g["compras"].mean(),
        "precision_compras": g["precision_compras"].mean(),
        "tasa_1": g["tasa_1"].mean(),
        "parametros": g["parametros"].first(),
        "segundos_por_entrenamiento": g["segundos"].first(),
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
    # Para comparar arquitecturas o datasets: se considera que una opción gana claramente si supera a la
    # referencia por más de un error estándar.
    t["gana_claramente"] = t["dif_media"] > t["error_estandar"]
    return t


def elegir_kernel(resultados: pd.DataFrame) -> str:
    """El 3x3 (menos pesos) es la referencia; el 5x5, si se corrió, se elige solo si gana claramente."""
    if "propia_5x5" not in set(resultados["modelo"]):
        return "propia_3x3"
    gana = diferencias_pareadas(resultados, referencia="propia_3x3").loc["propia_5x5", "gana_claramente"]
    return "propia_5x5" if gana else "propia_3x3"
