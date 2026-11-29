# Resumen de decisiones — TP Velas Japonesas

Todo lo que fuimos decidiendo, en orden y con el porqué de cada cosa.

## 1. Punto de partida

- **Consigna del profe:** clasificación binaria de imágenes de velas, etiqueta con un criterio financiero objetivo, píxeles de 0 a 1, comparar una foto larga contra una foto larga más una corta, y "no se compliquen".
- **Descartamos la propuesta previa del equipo** (transferencia entre sectores, Grad-CAM, TA-Lib): eran varias investigaciones en una y se alejaba de la consigna.

## 2. Tipo de pregunta

- De las 4 ideas iniciales elegimos **"¿supera una suba de X% en un horizonte?"**: se traduce directo en comprar o no comprar, y es el formato del ejemplo del profe.
- **Descartadas:** ganancia frente a riesgo (mal definida), dirección del precio (la más estudiada, poca señal), volatilidad (no dice si sube o baja) y "toca el objetivo antes que el stop" (necesita datos intradiarios).

## 3. Universo de empresas

- **Semiconductores:** pocas empresas y muy correlacionadas.
- **Software:** pocas con historia suficiente, y el umbral fijo quedaba muy desparejo entre empresas.
- **S&P 500:** es lo primero que compraría un inversor sin conocimientos de finanzas; empresas líquidas, 11 sectores para tener variedad, y un comité con criterio objetivo elige quién entra.
- **77 empresas, 7 por sector:**
    - Como ninguna foto puede compartir velas, cada empresa da ~3 fotos por año, así que hacen falta muchas empresas.
    - Con 77 hay 4.871 fotos y un test con margen de error del AUC de ±0,05.
    - Con menos, el test no alcanza para distinguir un AUC de 0,55 del azar; con más, entran empresas poco negociadas y crece el cómputo.
- **Selección:** las 7 de cada sector con más volumen negociado en dólares en 2005, el año anterior al período de estudio. Mide liquidez sin usar información del futuro. Elegir las más grandes de hoy habría metido a las ganadoras (Nvidia, Tesla).
- Una sola clase de acción por empresa: GOOG y GOOGL daban fotos idénticas.

## 4. La pregunta final (simplificada)

> ¿Puede una CNN que ve 12 velas semanales (~3 meses) anticipar si la acción sube 8% o más en las 4 semanas siguientes, acertando más que eligiendo al azar?

- **Velas semanales:** buscamos una mirada de mediano plazo; el detalle diario es ruido a esa escala. Lo sugirió el profe.
- **Umbral fijo de 8%:** simple y fácil de comunicar. Antes probamos uno relativo a la volatilidad de cada acción, pero lo descartamos para simplificar.
- **"Mejor que el azar"** = AUC mayor a 0,5 y precisión mayor a la proporción de 1 del período.
- Estable o baja = 0: no comprar también es una decisión útil.
- **Test secundario (el del profe):** agregar una foto de corto plazo, manteniendo todo lo demás igual.

## 5. Las imágenes

- **72×64 px**, 1 canal, dibujadas píxel por píxel con numpy:
    - Alto de 64: seguimos aproximadamente a Jiang et al.
    - Ancho de 72: 12 velas × 6 px (cuerpo de 5, mecha en el centro, 1 de separación).
- **No 180×180:** ese tamaño es para fotos reales. Nuestras imágenes son dibujos; agrandarlas solo suma píxeles sin información, o las borronea si las estira Keras.
- **Sin color:** si la vela sube o baja ya se ve en la forma (hueca = sube, rellena = baja). El color repetiría información y triplicaría la entrada.
- **Sin volumen:** nos interesa solo dónde se ubican las velas; el volumen puede agregar ruido, y así las velas ganan resolución.
- **Sin texto, ejes, fechas ni nombre de la empresa:** la empresa y la fecha quedan en el nombre del archivo y en el manifest, que la red no lee.

## 6. Leakage

- **Escala de la foto = mínimo y máximo de sus propias 12 velas.** Nada del futuro entra en la imagen.
- **¿El techo de la foto "enseña" que el precio va a bajar?** No. Con datos reales, el precio supera ese techo el 43% de las veces, y la tasa de subas es ~20% esté donde esté la última vela.
- **Un corte cada 16 semanas (12 + 4) por empresa, desfasado entre empresas:** las fotos de una empresa no comparten velas, y como cada empresa arranca en una semana distinta, los cortes no caen todos el mismo día. Las fotos que cruzan el borde entre bloques se descartan.
- **Partición por tiempo, nunca al azar:** las acciones de una misma semana van en la misma dirección el 71% de las veces; mezclar semanas entre train y test infla las métricas.
- **Chequeos automáticos en el código:** nada posterior al corte, sin fotos repetidas ni superpuestas, cada fecha en un solo bloque, ningún bloque comparte semanas con otro.

## 7. Partición y evaluación

- **Cross validation con 4 bloques:** 2006–09 (crisis), 2010–13 (recuperación), 2014–17 (mercado calmo) y 2018–22 (COVID y tasas). Sirve para decidir épocas y arquitectura, y para comparar A contra B.
- **El dataset arranca en 2006:** la primera foto usa las primeras 12 velas de 2006. 2005 solo se usa para elegir las empresas por volumen, así la selección no usa información del período.
- **Test final 2023–2026, usado una sola vez:** "cortar las últimas velas", como dijo el profe. Simula el uso real: aprender del pasado y predecir el futuro.
- **Datos reales del dataset:** la proporción de 1 va de 9,5% a 17% según el bloque. Cada bloque se compara contra su propia proporción de 1, no contra el accuracy. La primera prueba es sin pesos por clase.

## 7b. Arquitectura del modelo

- **CNN propia:** 3 bloques de Conv 3×3 + ReLU + MaxPool 2×2 (2 bloques para 6 velas), Flatten, un dropout de 0,3, una capa densa de 64 neuronas y salida sigmoid.
- **Por qué así:** el 3×3 es el estándar y apilado ve patrones de varias velas; el pooling 2×2 deja que la red combine velas a su manera; el Flatten conserva el orden temporal; y una sola capa densa alcanza con pocas fotos.
- **Sin regularizadores L1/L2, solo dropout:** combinados se interfieren.
- **Sin early stopping:** 30 épocas, y la cantidad final se elige mirando dónde se separan las curvas de train y validación.
- **5 semillas** por modelo, para separar diferencias reales del azar.
- **Corte de 0,7** para decir "comprar", fijado antes de correr.
- **VGG16 preentrenada** como comparación aparte, con la misma parte densa.

## 8. Benchmark y expectativas

- **Referencias internas:** predecir siempre 0, azar, comprar siempre y una regresión logística simple. Control extra: entrenar con las etiquetas mezcladas al azar tiene que dar AUC ~0,5.
- **Referencias externas:** Jiang, Kelly y Xiu (2023) y la réplica de BSIC (2026), que obtuvo AUC 0,517 con acciones grandes.
- **Lo esperable es un AUC de 0,50 a 0,55.** Si da 0,70 o más, primero se busca leakage.

## 9. Limitaciones declaradas

- **Sesgo de supervivencia:** faltan las empresas que quebraron (Lehman, SVB), que serían ceros; el dataset es optimista.
- **El umbral fijo favorece a las acciones volátiles:** la proporción de 1 va de 1% en Southern Co. a 27% en Apple.
- **Correlación con el mercado:** las fotos de semanas cercanas no son independientes, aunque sean de empresas distintas.

## 10. Herramientas y organización

- **yfinance en Colab:** `GOOGLEFINANCE` no deja leer datos históricos por código.
- **Carpetas `bloque/0` y `bloque/1`:** el formato que usa Keras, como en clase. Cada vuelta de la CV se arma juntando carpetas; el manifest permite rastrear cada foto; el dataset se guarda comprimido en Drive.
- **GitHub para código y documentación, Drive para el dataset, Colab para ejecutar.**
- **La bitácora (20 etapas) registra cada decisión con su porqué,** porque los profes valoran ver el proceso.
