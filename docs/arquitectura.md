# Arquitectura del modelo A

Usamos **dos arquitecturas**: una CNN propia con **kernel 3×3** y una red preentrenada (**VGG16**). El código está en [src/modelos.py](../src/modelos.py) y se corre en [notebooks/03_modelo_A.ipynb](../notebooks/03_modelo_A.ipynb).

## Las dos arquitecturas

| | CNN propia | VGG16 preentrenada |
|---|---|---|
| De dónde sale | Basada en Jiang, Kelly y Xiu (2023) | Material de clase (Chollet 5.3) |
| Capas | Bloques de Conv → BatchNorm → LeakyReLU → MaxPool 2×1. Filtros 32, 64, 128 | VGG16 de ImageNet, congelada |
| Bloques | **3** para 12 velas · **2** para 6 velas | fijo (13 capas) |
| Salida | Flatten → Dropout 0,5 → Dense(1, sigmoid) | igual |

- **Pooling 2×1:** achica solo el alto (el precio) y deja entero el ancho (el tiempo), para no perder dónde está cada vela.
- **Menos bloques en la ventana corta:** Jiang et al. también usan redes menos profundas cuando la ventana es más corta.
- **No es una réplica del paper:** tomamos los bloques y el pooling. Cambiamos el kernel, usamos la mitad de filtros y no usamos el stride ni la dilatación vertical de su primera capa.

## Kernel y receptive field

- **Kernel:** la ventana de pesos que recorre la imagen. Lo elegimos.
- **Receptive field:** cuántos píxeles de la foto original influyen en una neurona. Es consecuencia del kernel, el pooling y la cantidad de bloques. En la primera capa los dos coinciden.

Una vela mide 5 px más 1 de separación: ver 2 velas completas requiere 11 px de ancho.

| Kernel | 12 velas, 3 bloques | Velas completas | Pesos | 6 velas, 2 bloques | Velas completas | Pesos |
|---|---|---|---|---|---|---|
| **3×3** | 22×7 px | 1 | ~167 mil | 10×5 px | 1 | ~56 mil |
| **5×5** | 36×13 px | 2 | ~331 mil | 16×9 px | 1 | ~89 mil |

Receptive field final en alto × ancho. La capa densa combina después toda la foto.

- **3×3 (el que usamos):** el más chico y el habitual en el material de clase. Con ~3.000 fotos por vuelta conviene tener menos pesos. Cada neurona ve 1 vela completa; las relaciones entre velas las arma la capa densa.
- **5×5 (queda para más adelante):** con 12 velas llega a ver 2 velas completas (patrones como la envolvente), con el doble de pesos. Se activa poniendo `kernels: [3, 5]` en `config.yaml`.
- **Descartados:** 5×3, porque en el paper un día mide 3 px y acá una vela mide 6; y 4×4, porque no tiene píxel central y con padding `same` queda asimétrico.

## Qué se compara

Cross validation por bloques (cv1–cv4), 3 semillas. Se cambia **una sola cosa por vez**:

1. **Preentrenada:** VGG16 contra la CNN propia, solo en 12 velas (b/n y color). En 6 velas no se usa: la foto de 36 px apenas supera el mínimo de 32 y termina en 1 px de ancho.
2. **Color:** 12 velas en color contra 12 velas b/n, con cada modelo. Solo vale si tienen las mismas fotos y etiquetas.

El dataset de 6 velas (solo CNN propia) se reporta aparte: predice a 2 semanas, no a 4.

**Control:** la CNN propia en 12 velas b/n, con las etiquetas mezcladas, tiene que dar un AUC de ≈ 0,5.

**Regla de decisión (fijada antes de correr):** una opción reemplaza a la más simple solo si le gana por **más de un error estándar**, comparando vuelta por vuelta. Las referencias son la CNN propia y b/n. El test 2023–2026 no se mira para decidir.

## Estado de los datasets en Drive (29/11)

| Dataset | Empresas | Fotos | % de 1 en cv1–cv4 | Estado |
|---|---|---|---|---|
| 12-4 b/n | 77 | 4.871 | 9,5% a 17,3% | Bien |
| 6-2 b/n | 77 | 10.126 | 3,2% a 9,1% | Bien, pero con pocos 1: cv3 tiene ~62 |
| 12-4 color | 77 | 4.871 | 9,5% a 17,3% | Bien: mismas fotos, etiquetas y formas que b/n; solo cambia el color |

El color no es del todo redundante: en b/n no se distingue si sube o baja una vela con cuerpo de 1 o 2 px. Son el 11,4% de las velas, y el 75% de las fotos tiene al menos una.

## Decisiones fijas

- **Salida:** sigmoid con una neurona y binary crossentropy, como en `flags.py`.
- **Pesos por clase:** porque hay pocos 1.
- **Sin data augmentation:** voltear la foto invierte el tiempo o convierte una suba en una baja, y el zoom rompe la escala mín–máx.
- **Píxeles invertidos al cargar** (tinta = 1, fondo = 0): así el borde que agrega la convolución se lee como fondo.
- **Early stopping** con un 15% de las semanas del train, nunca con el bloque que se evalúa.

## Modelo B

Usa el mismo tronco de la CNN propia para la foto larga y le suma otra rama para la foto corta. Las dos se juntan después del Flatten (`modelos.cnn_b`).
