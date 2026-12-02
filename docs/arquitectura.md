# Arquitectura del modelo A

La arquitectura principal es una **CNN propia** con kernel 3×3. Como comparación aparte se prueba una red preentrenada (**VGG16**). El código está en [notebooks/modelo_1_cnn_12velas_bn.ipynb](../notebooks/modelo_1_cnn_12velas_bn.ipynb).

## CNN propia

```
Foto (64×72×1 en b/n · 64×72×3 en color · 64×36×1 en 6 velas), píxeles en [0, 1]
→ [Conv 3×3, ReLU → MaxPool 2×2] × 3 bloques (2 para 6 velas)   filtros 32, 64, 128
→ Flatten
→ Dropout 0,3
→ Dense 64, ReLU
→ Dense 1, sigmoid  = probabilidad de que suba 8% o más
```

| Decisión | Valor | Por qué |
|---|---|---|
| Kernel | 3×3 | El estándar (VGG, ResNet, material de clase). Dos capas de 3×3 ven lo mismo que una de 5×5 con menos pesos. Una vela mide 6 px, y la red ve patrones de varias velas apilando bloques |
| Bloques | 3 para 12 velas, 2 para 6 velas | El mapa final queda de 8×9 (12 velas) o 16×9 (6 velas) y conserva el orden temporal. Jiang et al. también usan menos bloques para ventanas más cortas |
| Pooling | Max pooling 2×2 | Deja que la red combine velas vecinas y encuentre patrones a su manera. El max funciona mejor que el promedio en imágenes de tinta sobre fondo |
| Activación | ReLU | La estándar |
| Final del tronco | Flatten | Conserva la ubicación (qué pasó al principio y qué al final de la foto). Un pooling global la perdería |
| Parte densa | 1 capa de 64 neuronas | Las convoluciones ya extraen los patrones; la densa los combina. Con ~3.000–4.000 fotos por vuelta no conviene más |
| Dropout | 0,3, uno solo, después del Flatten | Contra el overfitting. El material de clase recomienda valores no muy grandes |
| Regularizadores L1/L2 | No | Combinados con dropout se interfieren: los dos intentan apagar neuronas |
| Salida | 1 neurona sigmoid, binary crossentropy | La etiqueta es binaria; la salida es una probabilidad entre 0 y 1 |

**Pesos:** ~683.000 en 12 velas (~93.000 en las convoluciones y ~590.000 en la densa) y ~609.000 en 6 velas. Los dos llegan al Flatten con 9.216 números.

**Receptive field al final de las convoluciones:** 22×22 px en 12 velas (~3,5 velas) y 10×10 px en 6 velas (~1,7 velas). Después, la capa densa combina toda la foto.

## Entrenamiento

| Decisión | Valor | Por qué |
|---|---|---|
| Optimizador | Adam, learning rate 0,001 | El estándar |
| Batch | 64 | |
| Épocas | 30, **sin early stopping** | Se entrena siempre la misma cantidad y se guarda la curva por época (pérdida de train, pérdida y AUC de validación). La cantidad de épocas del modelo final se elige donde el AUC medio de validación es máximo, antes de que las curvas de train y validación se separen |
| Pesos por clase | **No** (primera prueba) | Se puede activar con `pesos_por_clase: true` para compararlo después |
| Semillas | 3 por modelo | Para separar diferencias reales del azar del entrenamiento. Si la variación entre semillas es del tamaño de las diferencias entre modelos, se sube a 10 |
| Normalización | Dividir por 255 | Los PNG van de 0 a 255 y la red aprende mejor con valores entre 0 y 1. Al ser un número fijo, no genera leakage |
| Píxeles invertidos al cargar | Tinta = 1, fondo = 0 | Ver la nota de abajo |
| Data augmentation | No | Espejar invierte el tiempo o convierte una suba en una baja, y el zoom rompe la escala |

**Nota sobre los píxeles invertidos.** No cambia el dibujo: las velas que suben siguen huecas y las que bajan, rellenas (y en color, verdes y rojas). Es solo cómo se cargan los números: en vez de fondo blanco = 1 y tinta = 0, se usa tinta = 1 y fondo = 0. Así, cuando la convolución agrega ceros alrededor de la foto (padding), esos ceros se leen como fondo vacío y no como tinta pegada al borde. Es la misma información.

## Decisión de "comprar"

La red devuelve, para cada foto, una probabilidad de que la acción suba 8% o más. Para convertirla en una decisión se usa un **corte de 0,7**, fijado antes de correr: si la probabilidad es 0,7 o más, "comprar".

- **El AUC no depende del corte:** mide si las fotos que subieron quedan con probabilidad más alta que las que no.
- **Con el corte se calculan** cuántas fotos compraría el modelo y su **precisión** (cuántas de esas efectivamente subieron), contra la proporción de 1 del bloque.
- **Sin pesos por clase, es posible que pocas fotos superen 0,7.** Si pasa, se informa como resultado: el modelo casi nunca está tan seguro.

## VGG16 preentrenada (comparación aparte)

- La VGG16 de ImageNet, congelada (Chollet 5.3). Reemplaza solo el tronco convolucional: la parte densa, el entrenamiento y el corte son los mismos que en la CNN propia, así la comparación cambia una sola cosa.
- Se usa solo en los datasets de 12 velas (b/n y color). En 6 velas no: la foto de 36 px de ancho apenas supera el mínimo de 32 que exige la VGG16.
- Recibe la foto vuelta a 0–255 y con 3 canales, como la espera la red preentrenada.

## Qué se compara

Cross validation por bloques (cv1–cv4). Se cambia **una sola cosa por vez**:

1. **CNN propia en los tres datasets:** 12-4 b/n (principal), 12-4 color y 6-4 b/n.
2. **VGG16 contra la CNN propia,** en los datasets de 12 velas.
3. **Color contra b/n,** con cada arquitectura. Solo vale si los dos tienen las mismas fotos y etiquetas.

**Para comparar arquitecturas o datasets:** se mira la diferencia de AUC vuelta por vuelta (mismas fotos de validación). Se considera que una opción gana claramente si supera a la referencia por más de un error estándar.

El primer dataset de 6 velas predecía a 2 semanas: cambiaba la pregunta y se descartó (ver bitácora, etapa 24). El nuevo predice a 4 semanas con los mismos cortes que el de 12 velas.

## Estado de los datasets en Drive (29/11)

| Dataset | Empresas | Fotos | % de 1 en cv1–cv4 | Estado |
|---|---|---|---|---|
| 12-4 b/n | 77 | 4.871 | 9,5% a 17,3% | Bien |
| 6-2 b/n | 77 | 10.126 | 3,2% a 9,1% | Descartado: predice a 2 semanas, otra pregunta |
| 6-4 b/n | 77 | 4.871 | 9,5% a 17,3% | Bien: mismas fotos y etiquetas que 12-4 b/n; solo cambian las velas dibujadas |
| 12-4 color | 77 | 4.871 | 9,5% a 17,3% | Bien: mismas fotos, etiquetas y formas que b/n; solo cambia el color |

El color no es del todo redundante: en b/n no se distingue si sube o baja una vela con cuerpo de 1 o 2 px. Son el 11,4% de las velas, y el 75% de las fotos tiene al menos una.

## Modelo B

Usa el mismo tronco de la CNN propia para la foto larga y le suma otra rama para la foto corta. Las dos se juntan después del Flatten y siguen con la misma parte densa. No se llegó a implementar en los notebooks: hubo un borrador en `src/modelos.py`, que se eliminó porque ningún notebook lo usaba (queda en el historial de git).
