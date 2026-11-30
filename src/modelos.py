# VGG16 y modelo B (para más adelante). El modelo 1 está en su notebook.
from tensorflow import keras
from tensorflow.keras import layers

FILTROS = [32, 64, 128]


def _salida(x, dropout: float, neuronas: int):
    x = layers.Flatten(name="flatten")(x)
    x = layers.Dropout(dropout, name="dropout")(x)
    x = layers.Dense(neuronas, activation="relu", name="densa")(x)
    return layers.Dense(1, activation="sigmoid", name="p_sube")(x)


def tronco_propio(entrada, bloques: int, kernel: int, prefijo: str = ""):
    x = entrada
    for i in range(bloques):
        x = layers.Conv2D(FILTROS[i], (kernel, kernel), padding="same", activation="relu",
                          name=f"{prefijo}b{i}_conv")(x)
        x = layers.MaxPooling2D((2, 2), name=f"{prefijo}b{i}_pool")(x)
    return x


def vgg16_preentrenada(forma, dropout: float = 0.3, neuronas: int = 64) -> keras.Model:
    from tensorflow.keras.applications import VGG16

    medias_bgr = [103.939, 116.779, 123.68]
    entrada = keras.Input(forma, name="foto")
    x = layers.Rescaling(scale=-255.0, offset=255.0, name="a_0_255")(entrada)   # (1 - t) * 255
    if forma[-1] == 1:
        x = layers.Concatenate(name="gris_a_bgr")(
            [layers.Rescaling(1.0, offset=-m, name=f"menos_media_{i}")(x) for i, m in enumerate(medias_bgr)])
    else:
        x = layers.Lambda(lambda t: t[..., ::-1] - medias_bgr, name="rgb_a_bgr")(x)
    base = VGG16(weights="imagenet", include_top=False, input_shape=(forma[0], forma[1], 3))
    base.trainable = False
    x = base(x, training=False)
    return keras.Model(entrada, _salida(x, dropout, neuronas), name="vgg16")


def cnn_b(forma_larga, forma_corta, kernel: int = 3, bloques_larga: int = 3, bloques_corta: int = 2,
          dropout: float = 0.3, neuronas: int = 64) -> keras.Model:
    larga = keras.Input(forma_larga, name="foto_larga")
    corta = keras.Input(forma_corta, name="foto_corta")
    xl = layers.Flatten()(tronco_propio(larga, bloques_larga, kernel, prefijo="L_"))
    xc = layers.Flatten()(tronco_propio(corta, bloques_corta, kernel, prefijo="C_"))
    x = layers.Dropout(dropout)(layers.Concatenate(name="concat")([xl, xc]))
    x = layers.Dense(neuronas, activation="relu", name="densa")(x)
    return keras.Model([larga, corta], layers.Dense(1, activation="sigmoid", name="p_sube")(x), name="B")
