# Bitácora de la investigación

Registro de cómo fuimos planteando y cambiando la investigación. Cada etapa tiene el mismo formato: **qué planteamos**, **qué opciones teníamos**, **qué decidimos**, **por qué** y **por qué no las otras opciones**.

Los números salen de precios diarios ajustados de Yahoo Finance (`yfinance`), descargados en noviembre de 2026. "Rueda" = día hábil de mercado.

---

## Etapa 0 — Punto de partida

**Qué planteamos.** Partimos de dos insumos:

- La consigna del profesor (audio transcripto): clasificación binaria de imágenes de velas, con una etiqueta definida por un criterio financiero objetivo. El ejemplo que dio fue "+5% un mes después". Pidió fotos reescaladas entre 0 y 1, sugirió comparar un modelo con una foto de largo plazo contra uno que además ve una foto de corto plazo, y dijo explícitamente "no se compliquen la vida".
- Una propuesta previa del equipo: estudiar si los patrones aprendidos se transfieren entre 5 sectores, usando Grad-CAM, los ~60 patrones de TA-Lib y una comparación con y sin leakage.

**Opciones.** (a) Seguir con la propuesta del equipo. (b) Partir de la consigna del profesor.

**Decisión.** Partir de la consigna del profesor.

**Por qué.** La consigna ya define un experimento claro, con una sola comparación (foto larga contra foto larga más foto corta), que se puede ejecutar bien en el tiempo del curso. Priorizamos una pregunta acotada con metodología correcta antes que una amplia con metodología floja.

**Por qué no la otra.** La propuesta del equipo eran en realidad cuatro investigaciones en una: transferencia entre sectores, interpretabilidad, catálogo de patrones y leakage. Cada parte tenía sus propios riesgos metodológicos, y en conjunto contradecía el "no se compliquen". Algunas ideas sobrevivieron en otra forma: la preocupación por el leakage es central en todo el diseño.

---

## Etapa 1 — Elegir el tipo de pregunta

**Qué planteamos.** Cuatro preguntas posibles:

1. Ganancia frente a riesgo: ¿la ganancia supera al retroceso en las próximas N velas?
2. Umbral de rentabilidad: ¿el precio toca +3% antes que −1,5%?
3. Dirección del precio: ¿cierra más arriba o más abajo dentro de N velas?
4. Volatilidad: ¿se viene un movimiento brusco?

**Decisión.** Una pregunta de tipo umbral: ¿supera el precio cierto nivel de suba en un horizonte fijo?

**Por qué.**

- Se traduce directo en una decisión de inversión (comprar o no) y en un resultado medible.
- Es el formato del ejemplo del profesor, con un criterio objetivo y verificable.
- Admite una etiqueta binaria, que es lo que pide la consigna.

**Por qué no las otras.**

- **(1) Ganancia frente a riesgo:** no estaba bien definida (¿qué ganancia, medida cuándo?). Con precios al azar, la ganancia máxima supera a la caída máxima alrededor del 50% de las veces, así que la etiqueta casi no informa nada. Es una versión menos precisa de la idea 2.
- **(3) Dirección del precio:** es la variante más estudiada y la que menos chances tiene de encontrar algo. Además, la idea de "filtrar los movimientos laterales" del test es una trampa: en la vida real no sabés de antemano que el precio va a lateralizar.
- **(4) Volatilidad:** es la más predecible, porque la volatilidad se agrupa en el tiempo. Pero no dice si el precio sube o baja, así que conecta mal con el objetivo de "ganar plata", que es central en la consigna.
- **Toque antes que stop (la 2 original):** la descartamos por simplicidad. Requiere velas intradiarias para saber qué barrera se tocó primero cuando ambas se tocan el mismo día. Nos quedamos con el cierre a horizonte fijo, como en el ejemplo del profesor.

---

## Etapa 2 — El problema del umbral fijo

**Qué planteamos.** Un umbral fijo no significa lo mismo en todas las empresas: +3% es mucho para Walmart y nada para Nvidia. Propusimos acotar a un solo sector para que un umbral único tuviera sentido.

**Qué encontramos.** Como cada foto se normaliza entre 0 y 1, **el modelo no ve la escala**. Un 3% en una acción tranquila y un 15% en una volátil dibujan la misma imagen. Con un umbral fijo, la etiqueta dependería de algo que la imagen no muestra (qué tan volátil es la empresa), y el modelo aprendería ruido.

**Decisión (provisoria).** Acotar el universo a empresas de volatilidad parecida. La etapa 4 cambia esta decisión por una mejor.

**Por qué.** Era la forma más directa de que un umbral único fuera razonable para todas las empresas.

**Por qué no las otras.**

- Un umbral distinto por empresa, elegido a mano, sería arbitrario y difícil de justificar.
- Dejar el umbral fijo sin acotar haría que la etiqueta midiera la volatilidad de la empresa en vez del patrón del gráfico.

---

## Etapa 3 — Primera propuesta de universo: semiconductores

**Qué planteamos.** Un sector volátil, líquido y muy seguido por el análisis técnico.

**Qué encontramos.**

- De 41 candidatas, quedaban 11 con tres filtros medidos solo en 2005–2018: historia desde 2005, liquidez de al menos USD 20M diarios y volatilidad anual entre 35% y 60%.
- Con una etiqueta de +8%, la proporción de casos positivos iba de 21% a 32% entre empresas (de 14% a 32% sin el filtro).

**Decisión (provisoria).** 11 semiconductoras con etiqueta +8%, partidas por años: train 2005–2018, validación 2019–2021, test 2022–2026.

**Por qué.**

- Volatilidad alta y más pareja dentro del grupo, que era lo que buscaba la etapa 2.
- Más de 20 años de historia.
- Los filtros se midieron con datos de train para no usar información del test.

**Por qué no las otras.**

- **Biotecnología:** se mueve por noticias (aprobaciones regulatorias) que no están en el gráfico.
- **Energía:** depende del precio del petróleo y la macro.
- **Cripto:** tiene poca historia y opera 7 días por semana.

---

## Etapa 4 — Semiconductores contra software, y umbral relativo

**Qué planteamos.** Las semiconductoras son pocas, se mueven juntas y siguen la tendencia alcista de la tecnología: riesgo de sesgo y de overfitting. Propusimos software, con más empresas y más variedad.

**Qué encontramos.**

| | Semiconductores (SMH) | Software (IGV) |
|---|---|---|
| Volatilidad anual | 30% | 24% |
| Años negativos (2005–2026) | 7 de 22 | 5 de 22 |
| Peor caída desde un máximo | −68% | −50% |
| Correlación semanal promedio entre empresas | 0,41–0,45 | 0,38–0,43 |

- Semiconductores resultó más volátil y más cíclico, no "solo alza".
- En software, las empresas más volátiles salieron a bolsa después de 2017, así que no tienen historia para un train que incluya crisis.
- Con historia desde 2015 quedaban 30 de software, pero con +8% fijo la proporción de positivos iba de 9% a 32%.
- Con un umbral **relativo a la volatilidad de cada acción** (+1 desvío) quedaba entre 14% y 23%.

**Decisión.** Reemplazar el umbral fijo por uno relativo: suba fuerte = más de 1 desvío de la volatilidad reciente de esa acción.

**Por qué.**

- Resuelve el problema de raíz. La imagen normalizada muestra formas relativas, y la etiqueta pasa a ser relativa también: "subió mucho para lo que esa acción suele moverse".
- Iguala la proporción de positivos entre empresas.
- Deja de ser necesario restringir el universo a empresas de volatilidad parecida.
- Se calcula con las 60 ruedas de la propia foto, así que no usa información futura.

**Por qué no las otras.**

- **Seguir con semis y umbral fijo:** pocas empresas, muy correlacionadas, y aun así la etiqueta variaba entre 21% y 32% según la empresa.
- **Software con umbral fijo:** la heterogeneidad era todavía peor (9% a 32%).
- **Etiqueta relativa al sector** (ganarle al ETF del sector): agregaba otra serie de datos y complejidad sin resolver la diferencia de volatilidad entre empresas.

---

## Etapa 5 — Cómo separar train y test

**Qué planteamos.** Tomar una ventana grande (10–20 años) y repartir las fotos al azar entre train y test, para que el modelo no aprendiera contextos puntuales.

**Qué encontramos.**

- Con fotos cada 5 ruedas, dos fotos seguidas comparten 55 de sus 60 velas. Repartidas al azar, casi cada foto de test tiene una gemela en train.
- Aun con empresas de 11 sectores distintos, en 20 ruedas una acción va en la misma dirección que la mayoría el **71%** de las veces (77% en software), y en 2020 la correlación subió a 0,55. Si train y test comparten fechas, las empresas de train delatan la dirección del mercado en las de test.

**Decisión.**

1. **Ninguna foto comparte velas con otra.** Los cortes van cada 80 ruedas (60 de foto + 20 de horizonte), en las mismas fechas para todas las empresas.
2. **El test va siempre en un período posterior al de entrenamiento.**

**Por qué.**

- La primera regla elimina las fotos gemelas y el solapamiento de etiquetas.
- La segunda evita que el modelo use el "clima" del mercado de esa semana, que en la práctica nunca se conoce de antemano.
- Juntas reproducen el uso real del modelo: aprender del pasado para decidir sobre el futuro.

**Por qué no las otras.**

- **Partición al azar:** aun sin velas compartidas, el factor mercado (71% de coincidencia) inflaría las métricas. Llegaríamos a la conclusión de que "las velas predicen" cuando lo que el modelo lee es el mercado de esa semana.
- **Fotos cada 5 ruedas** (más fotos): las fotos casi idénticas no aportan información nueva y obligan a una purga compleja.
- **Desfase al azar por empresa** (cortes en fechas distintas para cada una): no elimina el factor mercado, porque las ventanas igual se superponen en el tiempo. Además agrega complejidad que no podríamos defender como decisión propia. Preferimos cortes en fechas comunes, simples y fáciles de explicar.

---

## Etapa 6 — Un universo diverso: el S&P 500

**Qué planteamos.** Buscar un grupo variado de empresas que se muevan menos juntas, pero con una razón clara para estudiarlas juntas.

**Qué encontramos.** Con fotos sin solapamiento hay ~3 fotos por empresa por año. Un solo sector no tiene empresas suficientes.

**Decisión.** Usar acciones del **S&P 500**, mezclando sectores.

**Por qué.**

- **El usuario del modelo:** pensamos en alguien sin conocimientos de finanzas y sin otra información para decidir. Lo primero que hace un inversor así es ir a las empresas grandes y conocidas.
- **Criterio objetivo:** las elige un comité (tamaño, liquidez, ganancias positivas).
- **Practicidad:** son acciones líquidas, fáciles de comprar y vender, y con buenos datos.
- **Variedad:** los 11 sectores reducen el overfitting a un tipo de empresa.
- **Una vara natural:** para ese inversor, la alternativa al modelo es comprar el índice sin mirar.

**Por qué no las otras.**

- **Un solo sector** (semis o software): pocas empresas, muy correlacionadas, y no alcanzan las fotos sin solapamiento.
- **Conclusiones por sector:** con 7 empresas por sector, el test de cada sector tendría muy pocas fotos para concluir algo. Los sectores quedan solo como criterio de variedad.
- **Test en otros mercados** (Europa, Argentina): era interesante, pero ampliaba el alcance. Argentina, además, tiene poca liquidez y saltos de precio por devaluaciones.

---

## Etapa 7 — Una sola pregunta, con los términos dentro

**Qué planteamos.** No separar una pregunta "de negocio" y otra "de investigación": una sola pregunta que incluya qué es "suba fuerte" y qué es "azar".

**Decisión.**

> ¿Puede una red convolutiva que solo ve la imagen de las velas de los últimos 60 días hábiles (~3 meses) de una acción del S&P 500 anticipar si en los 20 días hábiles siguientes (~1 mes) esa acción va a subir más de un desvío estándar de su propia volatilidad reciente —es decir, más de lo que esa acción suele moverse en un mes—, acertando más seguido que si eligiera acciones al azar?

"Mejor que el azar" se mide con un AUC mayor a 0,5 y con una precisión (de las veces que la red dice "suba fuerte", cuántas lo fueron) mayor al porcentaje de subas fuertes del período evaluado, que es lo que acertaría alguien eligiendo al azar. Primero habíamos escrito "proporción histórica de subas fuertes", pero lo cambiamos porque no se entendía.

**Test secundario:** ¿mejora esa anticipación si la red además ve en detalle las velas diarias de los últimos 10 días hábiles?

- En el test secundario se mantiene todo constante (muestras, etiquetas, particiones, arquitectura de la rama larga y entrenamiento). Solo se agrega la rama de la foto corta.
- Cada modelo se entrena con 5 semillas, para separar una mejora real del azar propio del entrenamiento.

**Por qué.**

- Una sola pregunta con los términos dentro se puede verificar sin interpretación: cualquiera que lea el informe sabe exactamente qué cuenta como acierto.
- La pregunta principal es el objetivo general; el test secundario es el experimento que propuso el profesor.

**Por qué no las otras.**

- **Dos preguntas separadas:** duplicaban el objetivo y dejaban términos vagos ("mejor que el azar", "suba fuerte") para definir aparte.
- **Una tercera pregunta sobre estabilidad en distintos contextos:** la sacamos como hipótesis. Ese análisis queda solo como parte descriptiva de la evaluación (etapa 11).
- **Tres clases** (sube / estable / baja): se aleja de la clasificación binaria que pide el profesor y desbalancea las clases. "Estable" queda dentro del 0, que también es una decisión útil: no comprar.
- **Accuracy como métrica principal:** un modelo que siempre dice 0 acierta ~81%. Por eso usamos AUC y precisión frente a la tasa base.

---

## Etapa 8 — Fuente de datos

**Qué planteamos.** Repetir el flujo de clase: un Google Sheet con `GOOGLEFINANCE` y un Python que genera las fotos desde esa hoja.

**Qué encontramos.** Según la documentación de Google, los datos históricos de `GOOGLEFINANCE` no se pueden descargar ni leer desde la API de Sheets ni Apps Script: aparecen como `#N/A`.

**Decisión.** Usar `yfinance` directamente en Colab.

**Por qué.**

- Se descarga desde Python sin pasos manuales, así que el proceso es reproducible.
- Trae precios ajustados por splits y dividendos. Sin ese ajuste, un split 4:1 parecería una caída del 75%.
- Es la misma fuente que usa la réplica que tomamos como benchmark.

**Por qué no las otras.**

- **Google Sheets con `GOOGLEFINANCE`:** obligaría a copiar los valores a mano para 75 empresas y más de 20 años, con riesgo de errores, y no está claro cómo ajusta splits y dividendos. Si hace falta mostrar los datos en una planilla, el mismo Python puede escribirlos en un Sheet.

---

## Etapa 9 — Benchmark y expectativas

**Qué planteamos.** Con pocas fotos y una metodología estricta, esperamos métricas bajas. Métricas muy buenas podrían indicar leakage. Necesitamos referencias para comparar.

**Qué encontramos.**

- **Jiang, Kelly y Xiu (2023, *Journal of Finance*):** CNN sobre gráficos de acciones de EE.UU., test 2001–2019. Con imágenes de 20 días y horizonte de 20 días, la estrategia que compra el decil más alto y vende el más bajo obtiene un Sharpe de 2,2. Restringido a las 500 más grandes, el Sharpe sigue por encima de 1,0. Separan train y validación al azar dentro de 1993–2000.
- **Réplica de BSIC (2026):** 20 acciones grandes de EE.UU., `yfinance`, 2010–2025, horizonte de 20 días y partición temporal. Obtiene un AUC de 0,517, con un modelo que siempre predecía "sube".

**Decisión.** Dos niveles de benchmark:

- **Interno:** siempre 0, azar (AUC 0,5), comprar siempre y una regresión logística con datos simples (retorno y volatilidad de las 60 ruedas).
- **Externo:** los dos trabajos anteriores.

**Expectativa:** un AUC entre 0,50 y 0,55. Si da 0,70 o más, primero se revisa si hay leakage.

**Por qué.**

- El benchmark interno dice si la CNN aprende algo que no captura un modelo simple con los mismos datos. Si no le gana a la regresión logística, usar imágenes no se justifica.
- El externo ubica nuestros resultados en la literatura, y la réplica de BSIC es la más parecida a nuestro diseño (acciones grandes, partición temporal).

**Por qué no las otras.**

- **Modelos de Discord o Kaggle:** suelen no documentar su partición, y muchos tienen leakage. Preferimos fuentes citables y con metodología explícita.
- **Comparar solo contra 50% de aciertos:** con ~19% de positivos, esa vara es engañosa.

---

## Etapa 10 — Cantidad de empresas y cómo elegirlas

**Qué encontramos.** Con 55 empresas y un solo bloque de test de 3 años quedaban ~520 fotos de test, con un margen de error del AUC de ±0,06. Un AUC de 0,55 no se podría distinguir del azar.

**Decisión.** **75 empresas: las 7 de mayor volumen negociado en dólares de cada uno de los 11 sectores del S&P 500, medido en 2005** (el año anterior al período de estudio).

**Por qué.**

- Más empresas implica más fotos para entrenar y evaluar.
- Siete por sector garantiza variedad sin que un sector domine.
- El volumen negociado mide liquidez, que es lo que importa para un inversor que necesita comprar y vender fácil.
- Medirlo en 2005 evita usar información del período de estudio.
- Se calcula automáticamente en el código, así que la selección es reproducible.

**Por qué no las otras.**

- **Facturación (Fortune 500 de 2011):** la lista se arma a mano y queda cargada en retail, energía y salud.
- **Miembros del S&P 100 en 2011:** hay que reconstruir la lista histórica, y quedan sectores desbalanceados.
- **Muestra al azar por sector:** es la más limpia en lo estadístico, pero incluye empresas poco conocidas, lo que encaja menos con el usuario que imaginamos.
- **Las más grandes hoy:** elegiría a las ganadoras de hoy (Nvidia, Tesla…), que eran chicas al principio del período. Eso infla los resultados con información del futuro.
- **Limitación común:** partimos de los miembros actuales del índice, así que hay sesgo de supervivencia, y lo declaramos.

---

## Etapa 11 — Período, evaluación y normalización

**Qué planteamos.**

- Ampliar los años para cubrir distintos contextos macroeconómicos.
- El profesor sugirió evaluar "cortando las últimas velas" y viendo si el modelo acierta.
- El profesor advirtió que normalizar entre 0 y 1 puede filtrar información a través de los mínimos y máximos.

**Decisión.**

- **Período:** 2006 a octubre de 2026, ~4.900 fotos.
- **Desarrollo (2006–2022):** cross validation por bloques de tiempo, con 80 ruedas de margen entre bloques:
    - 2006–2009: crisis financiera.
    - 2010–2013: recuperación.
    - 2014–2017: mercado calmo.
    - 2018–2022: COVID, burbuja y suba de tasas.
- **Test final (2023 a octubre de 2026, ~900 fotos):** el modelo se entrena con todo el desarrollo y se evalúa una sola vez sobre este tramo.
- **Normalización:** cada foto se dibuja solo con sus 60 velas, con el mínimo y el máximo de esas velas.

**Por qué.**

- Veinte años incluyen al menos cuatro contextos macro distintos.
- La cross validation por bloques usa todo el desarrollo como test (una vez cada bloque), así que da una estimación más estable y permite ver cómo cambia el desempeño entre contextos.
- El test final al final del período es exactamente el uso real del modelo, como propuso el profesor.
- La normalización dentro de la foto solo usa información pasada, que ya está en el gráfico.

**Por qué no las otras.**

- **15 años (2011–2025):** quedaban menos fotos y se perdía la crisis de 2008.
- **Un único test de 3 años sin cross validation:** margen de error demasiado grande.
- **Cross validation al azar:** el leakage del factor mercado (etapa 5).
- **Graficar una serie larga y después recortar, o normalizar con mínimo y máximo de toda la serie:** la escala del eje reflejaría precios futuros. Es exactamente el leak que señaló el profesor.
- **Estandarizar con estadísticos de todo el dataset:** se calculan solo con train.
- **Control:** el código va a verificar automáticamente que ninguna foto use datos posteriores a su fecha de corte.

---

## Etapa 12 — Diseño de las imágenes y de las carpetas

**Qué planteamos.** Cómo dibujar las fotos (resolución de la foto larga, colores, herramienta) y cómo organizarlas en carpetas.

**Decisiones y justificación.**

**Foto larga en 12 velas semanales, no en 60 diarias.**

- Con 3 meses buscamos una mirada de mediano plazo. A esa escala, el detalle de cada día no es tan relevante y agrega ruido.
- Es lo que sugirió el profesor ("información semanal arriba, diaria de los últimos días abajo").
- Deja limpio el test A/B: la foto corta diaria aporta un detalle que la foto larga realmente no tiene.
- **Por qué no 60 diarias:** la foto corta serían las mismas 10 últimas velas que ya están en la larga. El modelo B solo agregaría zoom, no información nueva.

**Colores: fondo blanco, vela que sube con borde negro e interior blanco, vela que baja negra rellena.**

- Es la convención clásica de los gráficos de velas en blanco y negro.
- Distingue suba y baja en un solo canal de color: es la misma información con una imagen más simple para el modelo.
- **Por qué no velas verdes y rojas:** el color repite información que la forma ya muestra (si la vela está hueca o rellena) y triplica los canales de entrada.
- **Por qué no fondo negro** (como Jiang et al.): para la red no cambia nada, porque solo invierte los valores. Elegimos el formato que se lee mejor en el informe.

**6 px por vela (cuerpo de 5 px + 1 px de separación).**

- Con 3 px, una vela hueca tiene un solo píxel de interior. En velas de cuerpo chico, hueca y rellena se verían iguales.
- Con 5 px de cuerpo, el interior blanco se distingue siempre.

**Dibujo píxel por píxel con numpy.**

- Cada píxel queda exacto y repetible, sin bordes suavizados ni márgenes que agreguen grises sin información.
- **Por qué no mplfinance o matplotlib:** son más cómodos, pero obligan a sacar ejes y márgenes, y el suavizado de bordes cambia los valores de los píxeles.

**Carpetas por bloque de tiempo y por clase** (versión adaptada de lo que hicimos en clase).

- Keras lee las carpetas `0/` y `1/` directamente y toma el nombre de la carpeta como etiqueta.
- Al separar también por bloque, cada fold de la CV es simplemente juntar 4 carpetas, sin copiar fotos.
- El modelo B lee dos árboles paralelos (`larga/` y `corta/`) con los mismos nombres de archivo, en el mismo orden.
- **Por qué no carpetas `train/` y `test/` fijas:** la CV por bloques obligaría a copiar las fotos para cada fold.
- **Por qué no archivos `.npz` (arrays de numpy):** son más rápidos, pero menos familiares para el equipo y no se pueden mirar como imágenes. La lentitud de leer miles de archivos desde Drive se resuelve guardando la carpeta comprimida y descomprimiéndola en Colab al empezar.

---

## Etapa 13 — ¿La escala mín–máx le "enseña" al modelo un techo y un piso?

**Qué planteamos.** Si cada foto se estira entre su mínimo y su máximo, el borde de arriba y el de abajo podrían funcionar como un techo y un piso. El modelo aprendería que "de ahí no pasa", predeciría siempre lo contrario y eso inflaría las métricas.

**Qué encontramos** (33 acciones grandes de 11 sectores, 2006–2026, cortes cada 80 ruedas como en nuestro diseño: 2.178 fotos):

- En las 20 ruedas siguientes, el precio **supera el techo de la foto el 43% de las veces** y perfora el piso el 23%. En el 65% de las fotos rompe uno de los dos.
- Cuando el último cierre está cerca del techo (tercio superior), el precio lo rompe el **73%** de las veces.
- La proporción de subas fuertes es la misma sin importar dónde quede el último cierre: 21% si está abajo, 20% en el medio y 20% arriba.

| Dónde está el último cierre en la foto | Fotos | Etiqueta 1 | Rompe el techo | Rompe el piso |
|---|---|---|---|---|
| Tercio inferior | 520 | 21% | 7% | 61% |
| Medio | 633 | 20% | 24% | 21% |
| Tercio superior (cerca del techo) | 1.025 | 20% | 73% | 5% |

**Qué decidimos.** Mantener la escala mín–máx de la foto.

**Por qué.**

- **El techo y el piso no son límites del futuro:** son el máximo y el mínimo del pasado, lo mismo que ve cualquier persona que mira el gráfico. El precio los rompe en dos de cada tres fotos.
- **Todas las fotos tienen techo y piso en el mismo lugar** (los bordes), así que eso por sí solo no puede distinguir una foto con etiqueta 1 de una con 0. Lo único que cambia es dónde quedan las velas, y eso es información pasada.
- **La posición del último cierre no regala aciertos:** la tasa de 1 es ~20% en las tres zonas. Si el techo "enseñara" algo falso, el modelo se equivocaría durante el entrenamiento y lo corregiría.
- **La red no predice un precio dentro de la imagen:** devuelve una probabilidad de suba fuerte aprendida de las etiquetas, que sí reflejan cuando el precio rompió el techo.
- **Las métricas solo se inflarían si la escala usara precios futuros**, y eso está excluido por diseño y por un chequeo automático.

**Controles que agregamos.**

- **Etiquetas mezcladas al azar:** entrenar con etiquetas desordenadas tiene que dar un AUC de ~0,5. Si da más, hay una filtración en el proceso.
- **Modelo de solo posición:** una regresión logística que usa solo "dónde quedó el último cierre dentro del rango". Si la CNN no le gana, solo aprendió la posición.

---

## Etapa 14 — Replanteo simplificado y primer dataset real

**Qué planteamos.** La pregunta se había vuelto muy compleja. La simplificamos para concentrarnos en la estrategia del proyecto:

> ¿Puede una red convolutiva que ve 12 velas semanales (~3 meses) de una acción anticipar si en las 4 semanas siguientes subirá un 8% o más?

**Qué decidimos y por qué.**

- **Velas semanales tanto en la foto como en el horizonte, con un corte cada 16 semanas (12 + 4).** Ninguna foto comparte velas con otra, tampoco en los bordes entre bloques, así que no hace falta un margen extra.
- **Umbral fijo de 8%:** es simple y fácil de comunicar. Las diferencias de volatilidad entre empresas quedan declaradas como limitación (ver resultados).
- **Partición: 4 bloques de cross validation por años** (2006–09, 2010–13, 2014–17, 2018–22) **y test final 2023–2026.**
    - Cada fecha cae en un solo bloque para todas las empresas, así que no hay leakage por la misma semana.
    - El test final simula el uso real: entrenar con el pasado y predecir el futuro.
    - **Por qué no fotos al azar de todos los años:** aunque no se repitan fotos, las de una misma semana se mueven juntas, y el modelo leería el mercado de esa semana.
- **Sesgo de supervivencia:** al usar la lista actual del S&P 500 faltan empresas que quebraron o se hundieron, como Lehman en 2008 o SVB en 2023. Esas fotos serían 0, así que el dataset sobreestima los 1 y casi no muestra caídas que terminan mal. No se puede corregir con datos gratuitos, así que se declara como limitación.

**Qué encontramos al generar el dataset** (77 empresas, 68 fechas de corte, 5.236 fotos, ninguna descartada):

| Bloque | Fotos | % de etiqueta 1 |
|---|---|---|
| cv1 2006–2009 | 1.001 | 11,8% |
| cv2 2010–2013 | 1.078 | 5,2% |
| cv3 2014–2017 | 1.001 | 11,1% |
| cv4 2018–2022 | 1.232 | 9,6% |
| test 2023–2026 | 924 | 21,2% |

- **Las clases están muy desbalanceadas y cambian según la época:** entre 5% y 21% de etiquetas 1. Por eso las métricas son AUC y precisión frente a la tasa de 1 **de cada bloque**, y en el entrenamiento hay que usar pesos por clase.
- **Con el umbral fijo, la tasa de 1 depende de la empresa:** va de 0% (PepsiCo) a 32% (Amazon), y de 5,7% (consumo básico) a 14,9% (consumo discrecional). Era lo esperable con un % fijo; queda como limitación.
- **Error detectado y corregido:** GOOG y GOOGL (dos clases de acción de Alphabet) daban 26 fotos idénticas. Ahora se deja una sola clase por empresa, y el código verifica que no haya imágenes repetidas.
- Ejemplos de fotos generadas: `docs/img/ejemplos_fotos.png`.
