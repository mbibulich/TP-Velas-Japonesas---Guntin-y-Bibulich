# Arquitectura del modelo 1

Una **CNN propia** con kernel 3×3, la misma en los tres datasets. Arrancamos con una arquitectura acordada en el equipo y la fuimos cambiando de a una cosa por vez; las tablas muestran el valor inicial, el final y por qué cambió. El detalle de cada iteración está en la [bitácora](bitacora.md#etapa-12--iteraciones-del-modelo). El código está en [notebooks/modelo_1_cnn_12velas_bn.ipynb](../notebooks/modelo_1_cnn_12velas_bn.ipynb) (versión final: `modelo_1_cnn_12velas_bn_v5` en Drive).

## Red

```
Inicial:  [Conv 3×3, ReLU → MaxPool 2×2] × 3   filtros 32, 64, 128 → Flatten → Dropout 0,3 → Dense 64, ReLU → Dense 1, sigmoid
Final:    [Conv 3×3, ReLU → MaxPool 2×2] × 3   filtros  8, 16,  32 → Flatten → Dropout 0,5 → Dense 16, ReLU → Dense 1, sigmoid
```

Entrada: foto de 64×72×1 en b/n, 64×72×3 en color o 64×36×1 en 6 velas (que usa 2 bloques en vez de 3), con píxeles en [0, 1].

| Elemento | Inicial (acordado) | Final | Por qué |
|---|---|---|---|
| Kernel | 3×3 | 3×3 | El estándar. Dos capas de 3×3 ven lo mismo que una de 5×5 con menos pesos |
| Bloques | 3 en 12 velas, 2 en 6 velas | Igual | Con 3 bloques el mapa final (8×9) conserva el orden de las velas. La foto de 6 velas es la mitad de ancha y usa una red más chica, como Jiang et al. |
| Capas | Conv + ReLU | Igual | En la propuesta previa eran Conv + BatchNorm + LeakyReLU; elegimos lo más simple y lo visto en clase |
| Filtros | 32, 64, 128 | **8, 16, 32** | Con menos filtros la red memoriza más lento y el AUC no cambia. Probamos también 4/8/16: empeoró la pérdida y volvimos a 8/16/32 |
| Pooling | Max 2×2 | Igual | Deja que la red combine velas vecinas. Jiang et al. usan 2×1; probarlo queda como próximo paso |
| Final del tronco | Flatten | Igual | Conserva la ubicación de cada vela. Un pooling global la perdería |
| Parte densa | 64 neuronas | **16** | De 64 a 16 el AUC quedó igual. Probamos 8 y 4: más falsos positivos y, con 4, muchas fotos dejan la red "apagada". Volvimos a 16 |
| Dropout | 0,3, después del Flatten | **0,5** | Con 0,5 la red tarda más en memorizar (la pérdida de validación llega a 0,50 en vez de 0,65) |
| Regularizadores L1/L2 | No | No | Con dropout se interfieren: los dos intentan apagar neuronas |
| Salida | 1 neurona sigmoid, binary crossentropy | Igual | La etiqueta es binaria |

**Pesos de la red final:** 42.785 en 12 velas b/n (36.880 en la densa), 42.929 en color (solo cambia la primera capa: 224 pesos contra 80) y 38.145 en 6 velas. La inicial tenía ~683.000 en 12 velas.

## Entrenamiento

| Elemento | Inicial (acordado) | Final | Por qué |
|---|---|---|---|
| Optimizador | Adam, learning rate 0,001 | Igual | El valor por defecto |
| Batch | 64 | Igual | Estándar para ~3.000 fotos por vuelta |
| Épocas | 30, sin early stopping | Igual | Se guarda la curva por época y se usa la época con mejor AUC medio de validación (en la final: 1 en 12 y 6 velas, 3 en color) |
| Pesos por clase | No | **Sí, "balanced"** | Sin pesos, las probabilidades no pasaban de 0,23 y la red nunca decía "sube". Con pesos, cada clase pesa lo mismo en total |
| Corte para decir "sube" | 0,7 | **0,5** | Con 0,7 (y después con 0,5, sin pesos) la red nunca decía "sube". El AUC no depende del corte; la matriz de confusión y la precisión sí |
| Semillas | 5 | **3** | Bajamos a 3 para que la corrida sea más rápida. Se promedia el AUC de las 3 |
| Normalización | Dividir por 255 | Igual | Un número fijo: no usa datos y no genera leakage |
| Píxeles invertidos al cargar | Tinta = 1, fondo = 0 | Igual | El padding con ceros se lee como fondo y no como tinta pegada al borde. El dibujo no cambia |
| Data augmentation | No | No | Espejar invierte el tiempo o convierte una suba en una baja, y el zoom rompe la escala |

## Otras redes probadas

- **VGG16 preentrenada y congelada** (la vista en clase), con la misma parte densa: AUC 0,537, por debajo de la CNN propia. Se corrió en otra computadora (Keras), así que se compara con cuidado contra las corridas de Colab.

## Qué se evalúa

- **Cross validation por bloques de años** (cv1–cv4): elige las épocas y compara cambios de a uno.
- **Test 2023–2026,** una sola vez, con la red entrenada en los 4 bloques juntos y la época elegida en la CV.
- **Los tres datasets tienen las mismas fotos y etiquetas.** Entre 12 velas b/n y color solo cambia el color; entre 12 y 6 velas cambia cuántas velas se ven (y la cantidad de bloques).

Resultado de la red final:

| Dataset | AUC validación | AUC test | Minutos (12 entrenamientos) |
|---|---|---|---|
| 12 velas b/n | 0,576 | 0,516 | 5,0 |
| 12 velas color | 0,579 | 0,518 | 4,9 |
| 6 velas b/n | 0,554 | 0,509 | 4,2 |
