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


# ---------------------------------------------------------------- reglas simples de referencia

PX_VELA = 6


def medir_fotos(X) -> pd.DataFrame:
    """Lee de cada foto (tinta = 1, fondo = 0; b/n o color) unas pocas medidas, en píxeles de alto.
    En b/n no se sabe si una vela de cuerpo de 1 o 2 px subió o bajó: ahí se usa el centro del cuerpo."""
    n, alto, ancho, canales = X.shape
    tinta = X.max(axis=3) > 0.01
    abre, cierra, largo = [], [], []
    for x0 in range(0, ancho, PX_VELA):
        cuerpo, mecha = tinta[:, :, x0], tinta[:, :, x0 + 2] | tinta[:, :, x0]
        arriba, abajo = cuerpo.argmax(axis=1), alto - 1 - cuerpo[:, ::-1].argmax(axis=1)
        largo.append((alto - 1 - mecha[:, ::-1].argmax(axis=1)) - mecha.argmax(axis=1))
        fotos = np.arange(n)
        if canales == 3:            # color invertido: el verde tiene el primer canal en 1 y el rojo en ~0,14
            sube = X[fotos, arriba, x0, 0] > 0.5
            c, o = np.where(sube, arriba, abajo), np.where(sube, abajo, arriba)
        else:
            grande = abajo - arriba >= 2
            sube = ~tinta[fotos, np.minimum(arriba + 1, alto - 1), x0 + 1]      # hueca
            medio = (arriba + abajo) / 2
            c = np.where(grande, np.where(sube, arriba, abajo), medio)
            o = np.where(grande, np.where(sube, abajo, arriba), medio)
        abre.append(o); cierra.append(c)
    abre, cierra, largo = (np.stack(t, axis=1) for t in (abre, cierra, largo))
    # la fila 0 es el precio más alto: se cambia el signo para que más grande signifique más arriba
    return pd.DataFrame({"tendencia de toda la foto": abre[:, 0] - cierra[:, -1],
                         "posición del último cierre": -cierra[:, -1],
                         "tendencia de las últimas 3 velas": abre[:, -3] - cierra[:, -1],
                         "tamaño medio de las velas": largo.mean(axis=1)})


def referencias_simples(X, y, meta) -> pd.DataFrame:
    """AUC por vuelta de reglas de una sola variable. El sentido de cada regla ("más alto, más chance" o al
    revés) se elige con las otras 3 vueltas. La regla de la empresa no mira la foto: usa la proporción de 1
    que tuvo esa empresa en las otras 3 vueltas."""
    medidas, filas = medir_fotos(X), []
    for bloque_val in BLOQUES_CV:
        val = (meta["bloque"] == bloque_val).to_numpy()
        for regla in medidas.columns:
            v = medidas[regla].to_numpy()
            signo = 1 if roc_auc_score(y[~val], v[~val]) >= 0.5 else -1
            filas.append({"modelo": regla, "vuelta": bloque_val, "auc": roc_auc_score(y[val], signo * v[val])})
        tasa = pd.Series(y[~val]).groupby(meta["ticker"].to_numpy()[~val]).mean()
        p = meta["ticker"][val].map(tasa).fillna(y[~val].mean()).to_numpy()
        filas.append({"modelo": "qué empresa es (sin foto)", "vuelta": bloque_val, "auc": roc_auc_score(y[val], p)})
    return pd.DataFrame(filas)


def comparar_con_reglas(resultados: pd.DataFrame, reglas: pd.DataFrame, modelo: str) -> pd.DataFrame:
    """AUC por vuelta del modelo y de cada regla, y cuánto le gana (o pierde) el modelo a cada regla."""
    todo = pd.concat([resultados[resultados["modelo"] == modelo][["modelo", "vuelta", "auc"]], reglas])
    t = todo.groupby(["modelo", "vuelta"])["auc"].mean().unstack()
    t["auc_medio"] = t.mean(axis=1)
    for regla in reglas["modelo"].unique():
        d = diferencias_pareadas(todo, regla).loc[modelo]
        t.loc[regla, "modelo_menos_regla"], t.loc[regla, "error_estandar"] = d["dif_media"], d["error_estandar"]
        t.loc[regla, "vueltas_que_gana_el_modelo"] = d["vueltas_que_gana"]
    return t.sort_values("auc_medio", ascending=False)
