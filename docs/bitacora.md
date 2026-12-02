# Bitácora de la investigación

Cómo fue cambiando el trabajo, una etapa por decisión: qué probamos, qué decidimos y por qué. El diseño final (datos, control de leakage, red y resultado) está en [diseno.md](diseno.md).

Los números salen de precios ajustados de Yahoo Finance (`yfinance`), descargados en noviembre de 2026.

## Resumen: cómo cambiaron las decisiones clave

| Decisión | Primero | Final | Etapa |
|---|---|---|---|
| Pregunta | Patrones de velas de los manuales | ¿Sube 8% o más en 4 semanas? (binaria) | [0](#etapa-0--punto-de-partida), [1](#etapa-1--tipo-de-pregunta) |
| Qué es una "suba" | Más de 1 desvío de la acción | 8% fijo | [2](#etapa-2--qué-cuenta-como-suba) |
| Universo | Semiconductores, después software | 77 empresas del S&P 500, 7 por sector GICS, por volumen de 2005 | [3](#etapa-3--universo-de-un-sector-al-sp-500), [6](#etapa-6--cuántas-empresas-y-cuáles) |
| Train y test | Fotos al azar, cada 5 días | Bloques de años sin velas compartidas; test 2023–2026 una sola vez | [4](#etapa-4--cómo-separar-train-y-test), [8](#etapa-8--pregunta-simplificada-período-y-cross-validation) |
| Fuente de datos | `GOOGLEFINANCE` | `yfinance` en Colab | [5](#etapa-5--fuente-de-datos) |
| Ventana | 60 velas diarias | 12 velas semanales | [8](#etapa-8--pregunta-simplificada-período-y-cross-validation) |
| Foto | Con volumen | Sin volumen, 72×64 px en blanco y negro | [9](#etapa-9--cómo-se-dibuja-cada-foto) |
| Cortes | Mismas fechas para todas las empresas | Desfasados por empresa, con purga en los bordes | [10](#etapa-10--cortes-desfasados-por-empresa) |
| Red | Filtros 32/64/128, densa 64, dropout 0,3, sin pesos por clase, corte 0,7, 5 semillas | Filtros 8/16/32, densa 16, dropout 0,5, pesos por clase, corte 0,5, 3 semillas | [11](#etapa-11--arquitectura-acordada), [12](#etapa-12--iteraciones-del-modelo) |
| Datasets de control | 6 velas que predecía 2 semanas | Color y 6 velas a 4 semanas, con las mismas fotos | [13](#etapa-13--datasets-para-poner-a-prueba-decisiones) |

---

## Etapa 0 — Punto de partida

- **Nuestra primera idea:** que una red encontrara patrones de velas sola y ver si coincidían con los 16 de los manuales. La segunda: que aprendiera esos 16 patrones y comparar su peso en 5 sectores.
- **Decisión:** una clasificación binaria de fotos de velas, con una etiqueta objetiva: qué hizo el precio después. Las primeras ideas eran varias investigaciones en una, y reconocer un patrón no dice qué pasa después con el precio.

## Etapa 1 — Tipo de pregunta

- **Opciones:** ganancia frente a riesgo, tocar +3% antes que −1,5%, dirección del precio y volatilidad.
- **Decisión:** "¿supera el precio cierta suba en un horizonte fijo?". Se traduce en comprar o no comprar y admite una etiqueta binaria.
- **Por qué no las otras:** ganancia frente a riesgo estaba mal definida (con precios al azar se cumple ~50% de las veces); dirección es la más estudiada y la de menos señal; volatilidad no dice si sube o baja; "+3% antes que −1,5%" necesita velas dentro del día.
- **Salida:** empezamos con tres clases (sube más de 8%, entre −8% y +8%, baja más de 8%). Pasamos a binaria: una sola pregunta, y las pocas fotos no se reparten en tres clases desbalanceadas.

## Etapa 2 — Qué cuenta como "suba"

1. **Umbral fijo con empresas de volatilidad parecida.** Como cada foto se normaliza, la red no ve la escala: un 3% en Walmart y un 15% en Nvidia dibujan lo mismo. Acotar empresas dejaba muy pocas.
2. **Suba frente al desvío del S&P 500.** Interesante, pero complejizaba la pregunta y el armado del dataset.
3. **Más de 1 desvío de la volatilidad de la propia acción.** Igualaba la proporción de 1 entre empresas (de 14% a 23%), pero volvía la pregunta difícil de explicar y verificar.
4. **Final: 8% fijo en 4 semanas.** Simple: cualquiera sabe qué cuenta como acierto. La diferencia de volatilidad entre empresas queda como limitación.
- **Estable o baja = 0:** no comprar también es una decisión útil.

## Etapa 3 — Universo: de un sector al S&P 500

1. **Semiconductores:** de 41 candidatas quedaban 11 con historia desde 2005 y liquidez, y se mueven juntas.
2. **Software:** las más volátiles salieron a bolsa después de 2017, sin historia para incluir crisis.
3. **Final: S&P 500, mezclando sectores.** Un solo sector no da fotos suficientes, porque cada empresa aporta ~3 fotos por año. Además, es lo primero que miraría un inversor sin conocimientos de finanzas, las empresas las elige un comité con reglas públicas y son líquidas. Para ese inversor, la alternativa natural al modelo es comprar el índice sin mirar.
- **Descartados:** biotecnología (depende de noticias), energía (depende del petróleo), cripto (poca historia) y otros mercados (ampliaban el alcance).

## Etapa 4 — Cómo separar train y test

- **Primera idea:** repartir fotos al azar entre train y test, con fotos cada 5 días.
- **Qué encontramos:** dos fotos seguidas compartían 55 de 60 velas, y en 20 días una acción va para el mismo lado que la mayoría el **71%** de las veces. Repartidas al azar, train delataría la dirección del mercado en test.
- **Decisión:** ninguna foto comparte velas con otra, la validación se separa por bloques de años y el test va en el período más reciente. Así se reproduce el uso real: aprender del pasado para decidir sobre el futuro.

## Etapa 5 — Fuente de datos

- **Primera opción:** Google Sheets con `GOOGLEFINANCE`, como en clase. Según la documentación de Google, los datos históricos no se pueden leer desde código (aparecen como `#N/A`), y copiarlos a mano para 77 empresas y 20 años era propenso a errores.
- **Decisión:** `yfinance` en Colab. Se descarga sin pasos manuales, ajusta por splits y dividendos, y es la fuente de la réplica de BSIC que usamos de referencia.

## Etapa 6 — Cuántas empresas y cuáles

- **De 75 a 77:** la idea inicial eran 15 empresas por sector en 5 sectores armados por nosotras. Después usamos los 11 sectores GICS del S&P 500, con 7 por sector.
- **Por qué ~77:** con 55 empresas el test tenía ~520 fotos y un margen de error del AUC de ±0,06, así que un AUC de 0,55 no se distinguía del azar. Con 77 hay 4.871 fotos y un margen de ±0,05. Con más, entran empresas poco negociadas.
- **Cómo se eligen**, en orden:
    1. Estar hoy en el S&P 500.
    2. Tener datos desde principios de 2005.
    3. Quedarse con una sola clase de acción por empresa: GOOG y GOOGL daban 26 fotos idénticas.
    4. Tomar las 7 con más volumen negociado en dólares en 2005 de cada sector.
- **Por qué volumen de 2005:** mide liquidez sin usar información del período. Elegir las más grandes de hoy habría metido a las ganadoras (Nvidia, Tesla). La lista está en [diseno.md](diseno.md#universo-y-datos).

## Etapa 7 — La escala de la foto no enseña un techo

- **Duda:** si cada foto se estira entre su mínimo y su máximo, ¿el borde de arriba le "enseña" a la red que el precio no va a pasar de ahí?
- **Qué encontramos** (2.178 fotos de prueba): en el mes siguiente el precio supera el techo de la foto el **43%** de las veces, y la proporción de subas fuertes es la misma esté donde esté el último cierre (~20%).
- **Decisión:** mantener la escala mín–máx de las 12 velas. El techo es el máximo del pasado, el mismo que ve cualquiera que mira el gráfico. Normalizar con una serie más larga sí metería el futuro.

## Etapa 8 — Pregunta simplificada, período y cross validation

- **De 60 velas diarias a 12 semanales,** con horizonte de 4 semanas. Misma mirada de 3 meses, sin el ruido diario.
- **Período:** 2006 a octubre de 2026. 2005 se usa solo para elegir las empresas; al principio la primera foto usaba velas de 2005, y lo corregimos.
- **Cross validation con 4 bloques de años** (2006–09 crisis, 2010–13 recuperación, 2014–17 calma, 2018–22 COVID y tasas): cada foto de 2006–2022 valida una vez y se ve si el modelo funciona igual en una crisis que en un mercado calmo.
- **Test 2023–2026 aparte, usado una sola vez:** en la CV algunas vueltas entrenan con años posteriores a los que validan, así que solo el test simula el uso real.
- **Métricas:** AUC, matriz de confusión y precisión contra la proporción de 1 de cada bloque. No accuracy: decir siempre "no sube" acierta ~86%.

## Etapa 9 — Cómo se dibuja cada foto

- **72×64 px, píxel por píxel con numpy:** 12 velas × 6 px (5 de cuerpo + 1 de separación), mecha de 1 px (aproximadamente como Jiang et al.). Con 3 px de cuerpo, hueca y rellena casi no se distinguían. matplotlib suavizaba bordes y agregaba grises sin información.
- **No 180×180 como en clase:** ese tamaño es para fotos reales; estirar un dibujo solo suma píxeles o lo borronea.
- **Blanco y negro:** vela que sube hueca, que baja rellena. El color repite lo que ya muestra la forma (lo probamos después: etapa 13).
- **Primero con volumen, después sin volumen:** la primera versión tenía el volumen en las 12 filas de abajo. Lo sacamos para estudiar solo la ubicación y la forma de las velas, y el precio pasó de 51 a 64 filas. Ejemplos de las primeras fotos generadas: [ejemplos_fotos.png](img/ejemplos_fotos.png).
- **Carpetas `bloque/0` y `bloque/1`,** como en clase: cada vuelta de la CV junta carpetas sin copiar fotos. El dataset se guarda comprimido en Drive y un manifest permite rastrear cada foto.

## Etapa 10 — Cortes desfasados por empresa

- **Primero:** las 77 empresas cortaban en las mismas fechas. Al correr la grilla unas semanas, la proporción de 1 del test pasó de 21% a 10%: cada bloque eran solo 12 a 16 "momentos de mercado".
- **Decisión:** cada empresa arranca en una semana distinta (0 a 15, ~5 empresas por desfase, al azar con semilla fija), y dentro de cada empresa sigue habiendo un corte cada 16 semanas.
- **Purga:** se descartan las fotos que cruzan el borde entre dos bloques (288, ~6%), para que ningún período quede compartido.
- **Resultado:** 4.871 fotos, ~190 semanas de corte distintas por bloque y entre 9,5% y 17,3% de etiquetas 1. Con otra semilla, la proporción de 1 de cada bloque cambia como mucho 3,4 puntos.
- **Chequeos automáticos en los notebooks del dataset:** nada posterior al corte, sin fotos repetidas ni superpuestas, cada fecha en un solo bloque. Están detallados en [diseno.md](diseno.md#dónde-podría-haber-leakage-y-cómo-lo-evitamos).

## Etapa 11 — Arquitectura acordada

- **Propuesta previa:** cinco familias de red, Conv + BatchNorm + LeakyReLU y MaxPool 2×1, como Jiang et al. Eran muchas variantes para ~3.000 fotos por vuelta.
- **Acordada en el equipo:**
    - 3 bloques de Conv 3×3 + ReLU + MaxPool 2×2 (2 bloques en 6 velas), con filtros 32/64/128.
    - Flatten, dropout de 0,3 y una densa de 64.
    - Salida sigmoid.
    - Adam 0,001, batch 64 y 30 épocas sin early stopping.
    - Sin pesos por clase, corte de 0,7 para decir "sube" y 5 semillas.
- **MaxPool 2×2 y no 2×1:** no nos parece malo que se mezclen velas vecinas; la red puede encontrar patrones a su manera, y el Flatten conserva el orden.
- **VGG16 preentrenada,** la vista en clase, como comparación aparte.

## Etapa 12 — Iteraciones del modelo

Un cambio por vez, mirando el AUC de validación y las curvas de train contra validación (12 velas b/n):

| Prueba | AUC | Mejor época | Qué pasó |
|---|---|---|---|
| Iteración 0: arquitectura acordada | 0,575 | 2 | Memoriza: la pérdida de validación llega a 1,6 |
| Iteración 1: densa de 64 a 16 | 0,574 | 3 | Muy similar |
| Iteración 2: filtros 8/16/32 | 0,567 | 4 | Memoriza más lento (pérdida 0,65) |
| Iteración 3: dropout 0,5 | 0,569 | 5 | Memoriza más lento (pérdida 0,50) |
| Corte de 0,7 a 0,5 | 0,568 | 5 | La red nunca dice "sube": sus probabilidades no pasan de 0,23 |
| Pesos por clase * | 0,574 | 1 | Ahora dice "sube", con muchas falsas alarmas |
| Muestra estratificada * | 0,586 | — | Mezcla años: posible leakage. No queda |
| VGG16 congelada * | 0,537 | — | Por debajo de la CNN propia |
| Filtros 4/8/16 | ≈ 0,58 † | 2 | Empeoró la pérdida. Volvimos a 8/16/32 |
| Densa de 8 | ≈ 0,58 † | 2 | Muchos falsos positivos |
| Densa de 4 | 0,577 | 3 | Igual; muchas fotos dejan la red "apagada" |
| **Final: densa de 16** | **0,576** | **1** | Configuración final, con test |

\* Corridas en otra computadora (Keras y PyTorch); no se comparan directo con Colab. † Leído del gráfico de curvas: el valor exacto no quedó anotado.

**Otros cambios en el camino:**
- **Semillas de 5 a 3,** para correr más rápido.
- **El notebook pasó a ser uno solo,** sin módulos aparte.
- **Control de etiquetas mezcladas:** se sacó porque no detecta fotos compartidas entre train y validación; eso lo revisan los chequeos del dataset.

Curvas y Grad-CAM de la iteración 3 (corrida del 30/11): [curvas](img/curvas_12velas_bn.png), [aciertos](img/gradcam_aciertos_12velas_bn.png) y [errores](img/gradcam_errores_12velas_bn.png).

**Conclusión:** ningún cambio movió el AUC fuera de 0,567–0,580, ni el tiempo (4 a 5 minutos por dataset). Lo que cambia es qué tan rápido memoriza la red, no cuánto aprende.

## Etapa 13 — Datasets para poner a prueba decisiones

- **Color:** el primer dataset en color quedó con 23 empresas y 1.456 fotos porque Yahoo rechazó descargas. Lo rehicimos pintando las mismas fotos del b/n: mismas fotos, etiquetas y formas. **Resultado: no aporta** (AUC 0,579 contra 0,576, mismo tiempo). Verde y rojo dicen lo mismo que hueca y rellena.
- **6 velas que predecía 2 semanas: nuestro error.** Además de la ventana, cambiaba el horizonte y la proporción de 1 (3% a 9%). Estábamos respondiendo otra pregunta, y el AUC (0,578) no se podía comparar. Lo descartamos.
- **6 velas que predice 4 semanas:** mismas fotos y etiquetas que 12 velas; solo se dibujan las últimas 6. **Resultado: ver 3 meses ayuda un poco** (0,554 contra 0,576). Ojo: también cambia la cantidad de bloques (2 contra 3).
- **Aprendizaje:** para comparar una decisión hay que mantener fija la pregunta (horizonte, umbral, empresas y fechas) y cambiar una sola cosa.

## Etapa 14 — Resultado final

La tabla de AUC de validación y test de los tres datasets está en [diseno.md](diseno.md#resultado). Curvas, matrices de confusión y Grad-CAM de la corrida final: [resultados/modelo_1/](../resultados/modelo_1/).

- **Respuesta a la pregunta:** en validación la red le gana al azar por poco; en el test queda prácticamente en el azar, igual que la réplica de BSIC (0,517). Con ~900 fotos de test, el margen del AUC es de ±0,05.
- **Por qué cae en el test:**
    - La época se eligió mirando la validación.
    - 2023–2026 fue un mercado alcista, distinto de los años de validación.
    - La señal es muy chica.
- **La red aprende todo en la primera época y después memoriza:** la mejor época es la 1 en 12 y 6 velas (3 en color).
- **Falsos positivos, el error más caro:** cuando dice "sube" acierta 17% a 18% de las veces, contra 16,4% de subas reales en el test. Quien sigue un "sube" equivocado pierde plata.
- **Grad-CAM:** en los ejemplos, el rojo cae sobre las velas altas del principio y el fondo sin velas también pesa. Nuestra lectura es que la red mira dónde quedaron las velas (cuánto cayó), no su forma; Grad-CAM muestra dónde mira, no por qué.
- **Regla de un solo número (sacada):** calculamos que "dónde cerró la última vela" daba un AUC parecido al de la red. No pudimos verificar ese cálculo, así que lo sacamos de la presentación.
