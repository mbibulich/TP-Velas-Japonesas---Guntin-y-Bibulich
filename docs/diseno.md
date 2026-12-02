# Diseño de la investigación

Versión final de la pregunta, los datos, el control de leakage y la red, con cómo cambió cada decisión. El porqué de cada cambio, etapa por etapa, está en [bitacora.md](bitacora.md).

## Pregunta

> **¿Puede una red convolutiva que ve 12 velas semanales (~3 meses) de una acción del S&P 500 anticipar si en las 4 semanas siguientes (~1 mes) subirá un 8% o más, acertando más seguido que si eligiera al azar?**

- **Etiqueta:** 1 si Close(semana t+4) / Close(semana t) − 1 ≥ 8%; si no, 0. El 0 incluye "subió menos", "quedó igual" y "bajó".
- **Mejor que el azar:** AUC mayor a 0,5 y precisión mayor a la proporción de 1 del período evaluado (lo que acertaría alguien eligiendo fotos al azar).

| Elemento | Primera versión | Final | Por qué cambió |
|---|---|---|---|
| Velas de la foto | 60 diarias (~3 meses) | 12 semanales (~3 meses) | Misma mirada con menos ruido diario |
| Horizonte | 20 días hábiles | 4 semanas | Coherente con velas semanales |
| Qué es una "suba" | Más de 1 desvío de la volatilidad de la acción | 8% fijo | Más simple de explicar y verificar. La diferencia de volatilidad entre empresas queda como limitación |
| Salida | Tres clases (sube / estable / baja) | Binaria | Una sola pregunta y clases menos repartidas. La multiclase queda como próximo paso |

## Universo y datos

- **77 empresas del S&P 500:** las 7 de mayor volumen negociado en dólares en 2005 de cada uno de los 11 sectores GICS, tomadas de los miembros actuales del índice. Una sola clase de acción por empresa.
- **Cómo cambió:** primero un solo sector (semiconductores, 11 empresas; después software), luego 75 empresas en 5 sectores armados por nosotras, y por último 77 con los 11 sectores GICS. Un solo sector no daba fotos suficientes y sus empresas se mueven juntas.
- **Por qué así:** el usuario del modelo es un inversor sin conocimientos de finanzas, que empieza por las empresas grandes y conocidas; 7 por sector da variedad sin que domine ninguna industria; medir el volumen en 2005 evita usar información del período.
- **Datos:** velas semanales ajustadas de `yfinance`, de 2006 a octubre de 2026, con la fecha del viernes de cada semana. 2005 se usa solo para elegir las empresas. Primero intentamos con `GOOGLEFINANCE` en Google Sheets, pero no deja leer datos históricos desde código.

| Sector | Empresas |
|---|---|
| Comunicaciones | GOOGL, VZ, CMCSA, T, DIS, OMC, TTWO |
| Consumo discrecional | EBAY, HD, AMZN, LOW, BBY, MCD, SBUX |
| Consumo básico | WMT, MO, PG, KO, TGT, PEP, COST |
| Energía | XOM, VLO, CVX, COP, SLB, HAL, OXY |
| Financiero | C, BAC, AIG, GS, JPM, MS, AXP |
| Salud | PFE, AMGN, JNJ, UNH, MRK, LLY, MDT |
| Industriales | GE, JCI, BA, CAT, MMM, DD, RTX |
| Tecnología | MSFT, INTC, AAPL, CSCO, QCOM, ORCL, IBM |
| Materiales | NEM, NUE, FCX, IP, APD, LIN, PPG |
| Inmobiliario | WY, SPG, AMT, VMRK, BXP, HST, PSA |
| Servicios públicos | EXC, D, DUK, ETR, SO, PCG, NEE |

## Fotos

- **Un corte cada 16 semanas por empresa** (12 de foto + 4 de horizonte), **desfasado entre empresas** (0 a 15 semanas, ~5 empresas por desfase, al azar con semilla fija). Las fotos de una empresa nunca comparten velas. Al principio todas las empresas cortaban en las mismas fechas, y cada bloque quedaba con solo 12 a 16 "momentos de mercado".
- **Purga en los bordes:** las fotos que cruzan el borde entre dos bloques se descartan (288, ~6%).
- **Imagen de 72×64 px**, dibujada píxel por píxel con numpy: fondo blanco, vela que sube hueca y vela que baja negra rellena, mecha de 1 px, 6 px por vela (5 de cuerpo + 1 de separación). Sin ejes, fechas ni nombre de la empresa.
- **Sin volumen:** la primera versión tenía el volumen en las 12 filas de abajo. Lo sacamos para estudiar solo la ubicación y la forma de las velas, y el precio ganó resolución (de 51 a 64 filas).
- **Escala:** mínimo y máximo de las 12 velas de la foto. Nada del horizonte entra a la imagen.
- **Píxeles:** PNG con dos valores (0 y 255), divididos por 255 al cargarlos.

## Flujo de datos y control de leakage

Qué entra al modelo, qué lee y qué esperamos que salga, y por qué ningún dato del futuro llega a la entrada.

**Regla central:** todo lo que ve el modelo termina en la semana de corte *t*. Lo posterior a *t* se usa solo para corregir, es decir, para la etiqueta.

### Una muestra en el tiempo

```
        FOTO (lo que ve el modelo)                       HORIZONTE (solo para corregir)
 ├────────── 12 velas semanales ──────────┤├──── 4 velas semanales ────┤
 t-11                                     t  t+1                     t+4

 Escala de la imagen = mín y máx de las 12 velas de la foto    → solo pasado
 Etiqueta            = 1 si Close(t+4) / Close(t) − 1 ≥ 8%     → usa el futuro, pero NO entra al modelo
 Próximo corte: t + 16 → la foto siguiente empieza en t+5 (no comparte ninguna vela)
```

### De los datos crudos a la predicción

```mermaid
flowchart LR
    A["yfinance<br/>velas semanales ajustadas<br/>77 empresas, 2006–2026"] --> B["Corte en la semana t<br/>(cada 16 semanas,<br/>desfasado por empresa)"]

    B --> C["Velas t-11 … t"]
    B --> H["Velas t+1 … t+4"]

    C --> E["Escala con mín/máx<br/>de esas 12 velas"]
    E --> F["Dibujo con numpy<br/>72×64 px"]

    H --> L["Etiqueta 0/1<br/>¿subió 8% o más?"]

    F --> M["CNN"]
    M --> P["Salida:<br/>probabilidad de suba ≥ 8%<br/>(0 a 1)"]

    P --> X{"Comparar"}
    L --> X
    X --> R["Métricas<br/>AUC, precisión vs azar,<br/>matriz de confusión"]

    classDef ve fill:#e7f1fb,stroke:#1a73e8;
    classDef corrige fill:#f9ece7,stroke:#d9480f;
    class C,E,F,M,P ve;
    class H,L corrige;
```

- **Azul:** lo que ve el modelo. Todo usa datos hasta *t*.
- **Naranja:** lo que solo sirve para corregir. Usa datos posteriores a *t* y nunca entra a la red.
- La etiqueta solo entra al entrenamiento como "respuesta correcta". En test se compara contra la salida del modelo.

### Entrada, lectura y salida del modelo

| | |
|---|---|
| **Entrada** | 1 imagen de 72×64 px, 1 canal, valores de 0 a 1 |
| **Qué lee** | La forma y la ubicación de 12 velas semanales, hasta *t* |
| **Qué NO lee** | Volumen, empresa, sector, fecha, precio en dólares, nada posterior a *t* |
| **Salida** | Probabilidad de que la acción suba 8% o más en las 4 semanas siguientes |
| **Decisión** | "Sube" si la probabilidad es 0,5 o más (cómo se llegó a ese corte: [Entrenamiento](#entrenamiento)) |
| **Se compara contra** | La etiqueta real (0/1) |

### Partición en el tiempo

```mermaid
gantt
    dateFormat YYYY-MM-DD
    axisFormat %Y
    section Cross validation
    cv1 · crisis 2008            :b1, 2006-01-01, 2009-12-31
    cv2 · recuperación           :b2, 2010-01-01, 2013-12-31
    cv3 · mercado calmo          :b3, 2014-01-01, 2017-12-31
    cv4 · COVID y tasas          :b4, 2018-01-01, 2022-12-31
    section Test final
    Se usa una sola vez          :crit, t, 2023-01-01, 2026-10-31
```

Cada foto va al bloque que contiene toda su ventana (12 + 4 semanas); las que cruzan un borde se purgan, así ningún período se comparte entre bloques. Gracias al desfase por empresa, cada bloque tiene ~190 semanas de corte distintas en vez de 12 a 16:

| Bloque | Rol | Fechas de corte distintas | Fotos | % de etiqueta 1 |
|---|---|---|---|---|
| cv1 2006–2009 | Cross validation | 193 | 929 | 17,3% |
| cv2 2010–2013 | Cross validation | 194 | 934 | 10,5% |
| cv3 2014–2017 | Cross validation | 194 | 934 | 9,5% |
| cv4 2018–2022 | Cross validation | 246 | 1.185 | 16,1% |
| test 2023–2026 | Test final | 185 | 889 | 16,4% |
| **Total** | | | **4.871** | |

### Dónde podría haber leakage y cómo lo evitamos

| Riesgo | Cómo pasaría | Control en el diseño | Chequeo automático en el notebook |
|---|---|---|---|
| Escala con datos futuros | Normalizar con el mín/máx de una serie más larga o que incluya el horizonte | Mín/máx solo de las 12 velas de la foto | `assert` de que la foto termina en el corte y el horizonte empieza después |
| Fotos que comparten velas | Cortes demasiado seguidos | Cortes cada 16 semanas | `assert` de que la foto siguiente de cada empresa empieza después del horizonte de la anterior |
| Fotos repetidas | Dos clases de acción de la misma empresa (GOOG/GOOGL) | Una sola clase por empresa | `assert` sin duplicados de empresa y fecha, y sin imágenes idénticas (huella) |
| Factor mercado (la misma semana en train y test) | Repartir fotos al azar, o fotos que cruzan el borde entre bloques | Bloques por fecha + purga de las fotos que cruzan un borde | `assert` de que cada fecha está en un solo bloque y de que ningún bloque comparte semanas con el siguiente |
| Elegir empresas con información del período | Ranking de capitalización de hoy | Volumen de 2005 | El código de selección solo baja datos de 2005 |
| Ajustar el modelo mirando el test | Probar variantes contra el test | Las variantes se comparan solo en la CV; el test se corre una vez | Registro en la bitácora |

### ¿El techo y el piso de la foto le enseñan algo falso al modelo?

No. Con 2.178 fotos reales, el precio supera el techo de la foto el **43%** de las veces en el mes siguiente. La proporción de subas fuertes fue la misma esté donde esté el último cierre (~20% abajo, en el medio o arriba). El techo es el máximo del pasado, el mismo que ve cualquiera que mira el gráfico. Ver la [etapa 7 de la bitácora](bitacora.md#etapa-7--la-escala-de-la-foto-no-enseña-un-techo).

### Señales de alarma al ver resultados

- **AUC de 0,70 o más:** muy por encima del [benchmark](#benchmark) (0,50–0,55). Primero se busca leakage.
- **Mucha diferencia entre la CV y el test final:** posible ajuste de más en desarrollo, o diferencias de mercado entre períodos (la proporción de 1 va de 10% a 19% según el bloque).

## Datasets

Los tres datasets tienen las mismas fotos, etiquetas y bloques. Entre 12 velas b/n y color solo cambia el color; entre 12 y 6 velas cambia cuántas velas se ven (y la cantidad de bloques de la red).

| Dataset | Qué cambia respecto del principal | Para qué |
|---|---|---|
| 12-4 blanco y negro | — (principal) | La pregunta |
| 12-4 color | Velas verdes y rojas, mismas fotos y etiquetas | ¿El blanco y negro pierde información? |
| 6-4 blanco y negro | Se dibujan solo las últimas 6 velas, mismas fotos y etiquetas | ¿Hacen falta 3 meses de historia? |
| ~~6-2 blanco y negro~~ | Predecía a 2 semanas | Descartado: cambiaba la pregunta, no solo la ventana |

En Drive, cada dataset está en `Datasets velas/<nombre>/` con `imagenes.zip` (fotos en `imagenes/<bloque>/<0|1>/`), `manifest.csv` y `ejemplos.png`.

## Arquitectura de la red

Una **CNN propia** con kernel 3×3, la misma en los tres datasets. Arrancamos con una arquitectura acordada en el equipo y la fuimos cambiando de a una cosa por vez; las tablas muestran el valor inicial, el final y por qué cambió. El detalle de cada iteración está en la [bitácora](bitacora.md#etapa-12--iteraciones-del-modelo). El código está en [notebooks/modelo_1_cnn_12velas_bn.ipynb](../notebooks/modelo_1_cnn_12velas_bn.ipynb) (versión final: `modelo_1_cnn_12velas_bn_v5` en Drive).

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

**Otras redes probadas:** VGG16 preentrenada y congelada (la vista en clase), con la misma parte densa: AUC 0,537, por debajo de la CNN propia. Se corrió en otra computadora (Keras), así que se compara con cuidado contra las corridas de Colab.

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

## Evaluación

- **Cross validation (2006–2022):** 4 vueltas; en cada una, un bloque valida y los otros 3 entrenan. Sirve para elegir épocas y comparar cambios de a uno. En algunas vueltas se entrena con años posteriores a los que se validan, así que no responde "¿sirve para invertir?".
- **Test final (2023–2026):** se entrena con todo 2006–2022 (los 4 bloques juntos, con la época elegida en la CV) y se evalúa una sola vez. Es el resultado principal. La primera idea era repartir fotos al azar entre train y test, pero las acciones de una misma semana van para el mismo lado el 71% de las veces: el modelo leería el mercado de esa semana.
- **Métricas:** AUC (promedio de 3 semillas), matriz de confusión, precisión y recall de "sube" con corte 0,5, y minutos de entrenamiento. No se usa accuracy: decir siempre "no sube" acierta ~86%.
- **Desbalance:** entre 9,5% y 17,3% de etiquetas 1 según el bloque. Se entrena con pesos por clase (la primera prueba fue sin pesos).

## Benchmark

| Tipo | Referencia |
|---|---|
| Interno | Azar (AUC 0,5) · proporción de 1 del período (13,5% en validación, 16,4% en test) · decir siempre "no sube" |
| Externo | Jiang, Kelly y Xiu (2023): CNN sobre gráficos de acciones de EE.UU., señal modesta, con train y validación separados al azar · réplica de BSIC (2026): AUC 0,517 con 20 acciones grandes y partición por tiempo |

**Expectativa:** un AUC entre 0,50 y 0,55. Si daba 0,70 o más, primero se buscaba leakage ([señales de alarma](#señales-de-alarma-al-ver-resultados)).

## Resultado

| Dataset | AUC validación | AUC test | Minutos (12 entrenamientos) |
|---|---|---|---|
| 12 velas b/n | 0,576 | 0,516 | 5,0 |
| 12 velas color | 0,579 | 0,518 | 4,9 |
| 6 velas b/n | 0,554 | 0,509 | 4,2 |

En validación la red le gana al azar por poco; en el test queda prácticamente en el azar, igual que la réplica de BSIC. Más de 10 cambios de a uno dejaron el AUC de validación entre 0,567 y 0,580. La lectura de estos números (por qué cae en el test, falsos positivos, Grad-CAM) está en la [etapa 14 de la bitácora](bitacora.md#etapa-14--resultado-final).

## Limitaciones

- **Sesgo de supervivencia:** solo entran empresas que hoy siguen en el índice. Faltan las que quebraron (Lehman en 2008, SVB en 2023), cuyas fotos serían 0.
- **Umbral fijo de 8%:** favorece a las acciones volátiles, y la foto normalizada no muestra esa diferencia.
- **Correlación con el mercado:** las fotos de semanas cercanas no son independientes, aunque sean de empresas distintas.
- **Test en un solo contexto:** 2023–2026 fue un mercado alcista.
- **Validez externa:** los resultados valen para acciones grandes de EE.UU. entre 2006 y 2026.

## Próximos pasos

Salida multiclase, suba relativa al S&P 500 o a la volatilidad de la acción, max pooling de 2×1, sumar una foto de corto plazo en otra rama de la red y ver si la red también anticipa caídas de 8%.
