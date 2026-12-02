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

---

## Etapa 15 — Justificación del dataset: empresas, imágenes, carpetas y cross validation

Antes de generar el dataset definitivo dejamos por escrito por qué cada decisión es la que es.

### 15.1 ¿Por qué 77 empresas?

**El punto de partida: cuántas fotos da cada empresa.** Ninguna foto puede compartir velas con otra, así que cada foto ocupa 16 semanas (12 de imagen + 4 de horizonte). Eso da 52 / 16 ≈ **3,25 fotos por empresa por año**. Con 2006 a octubre de 2026 son **68 fechas de corte**, así que cada empresa aporta como mucho 68 fotos. La cantidad total de fotos depende casi solo de cuántas empresas usemos.

**Lo que necesitábamos:**

1. **Suficientes fotos para entrenar una CNN chica.** Como referencia, el ejemplo de Chollet de perros y gatos entrena con 2.000 imágenes. Con 77 empresas tenemos 5.236 fotos: entre 3.080 y 3.310 para entrenar en cada vuelta de la cross validation, y 4.312 para el modelo final.
2. **Un test que permita sacar conclusiones.** Con 924 fotos de test y ~20% de etiquetas 1, el margen de error del AUC es de alrededor de ±0,05. Con muchas menos empresas (por ejemplo 30, unas 360 fotos de test), el margen sería de ±0,08 o más, y un AUC de 0,55 (lo esperable según el benchmark) no se podría distinguir del azar.
3. **Variedad sin que domine una industria.** El S&P 500 tiene 11 sectores GICS. Tomar la misma cantidad de cada uno garantiza un dataset balanceado por industria.
4. **Un tamaño manejable en Colab.** Bajar datos, dibujar fotos y entrenar varias veces (4 vueltas de CV × 2 modelos × 5 semillas) tiene que entrar en el tiempo y la memoria de Colab.

**Por qué 7 por sector, y no otro número:**

- 7 × 11 = **77**: cumple los puntos 1 y 2, que era lo que buscábamos (~75).
- **Con menos** (por ejemplo 5 por sector = 55), el test bajaba a ~660 fotos y el margen de error subía a ±0,06.
- **Con más** (10 o más por sector), entran empresas cada vez menos negociadas y menos conocidas, que se alejan del inversor que imaginamos. También crece el tiempo de cómputo, y algunos sectores, como inmobiliario, tienen pocas empresas con datos desde 2005.
- **Por qué no todo el S&P 500** (~400 empresas con datos desde 2005, ~27.000 fotos): daría más datos, pero incluye empresas chicas y poco líquidas, multiplica el tiempo de descarga y de entrenamiento, y para un trabajo de clase no cambia la lógica del experimento.
- El número es un parámetro del notebook (`N_POR_SECTOR`). Si hiciera falta más datos, se puede subir sin cambiar nada más.

### 15.2 ¿Cómo se eligen las 77?

| Paso | Qué hace | Por qué |
|---|---|---|
| 1. Lista actual del S&P 500 (Wikipedia) | Parte de ~500 empresas grandes de EE.UU., cada una con su sector GICS | Un criterio objetivo (lo define un comité) y el lugar donde empezaría un inversor sin conocimientos de finanzas |
| 2. Datos desde principios de 2005 | Quedan solo las empresas con al menos 200 días de datos en 2005 y el primer dato antes del 15/01/2005 | Cada empresa tiene que estar presente en todo el período, incluso en el primer bloque |
| 3. Una sola clase de acción por empresa | Si una empresa cotiza con dos clases (GOOG y GOOGL), queda la más negociada | Dos clases de la misma empresa dan la misma foto dos veces: lo detectamos al probar el código (26 fotos idénticas) |
| 4. Volumen negociado en dólares de 2005 | Mediana diaria de precio × cantidad de acciones operadas, con precios sin ajustar | Mide liquidez real: qué tan fácil es comprar y vender. La mediana no se deja llevar por días raros |
| 5. Las 7 con más volumen de cada sector | 7 × 11 = 77 empresas | Balance por industria con las empresas más líquidas de cada una |

**Por qué volumen negociado y por qué 2005:**

- Es la medida que le importa a un inversor común: poder entrar y salir al precio de mercado.
- Se mide en 2005, el año anterior al primer corte. Así la selección no usa nada de lo que pasa en el período estudiado.
- Si eligiéramos por tamaño de hoy, entrarían las ganadoras de los últimos 20 años, como Nvidia o Tesla, que en 2005 eran chicas. Eso inflaría las subas con información del futuro.

**Alternativas descartadas** (ver etapa 10):

- Facturación (Fortune 500): hay que armar la lista a mano y queda desbalanceada por sector.
- Miembros del S&P 100 en 2011: hay que reconstruir la lista histórica.
- Muestra al azar: entran empresas poco conocidas.
- Las más grandes de hoy: usa información del futuro.

**Limitaciones de este criterio:**

- **Sesgo de supervivencia:** partimos de la lista actual, así que faltan empresas que quebraron o salieron del índice.
- **Sector actual:** el sector es el de la clasificación de hoy. Por ejemplo, Alphabet figura en Comunicaciones aunque en 2005 se la consideraba tecnológica. Como el sector solo se usa para garantizar variedad, no cambia el experimento.

**Las 77 empresas:**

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

### 15.3 ¿Por qué las imágenes se ven así?

```
 ┌──────────────── 72 px (12 velas × 6 px) ────────────────┐
 │                                                          │  ↑
 │   velas: 51 filas de precio                              │  51 px
 │   (escala = mín y máx de las 12 velas de la foto)        │  ↓
 ├──────────────────────── 1 fila libre ────────────────────┤
 │   volumen: 12 filas, en gris                             │  12 px
 └──────────────────────────────────────────────────────────┘
   Total: 72 × 64 = 4.608 píxeles, 1 canal (escala de grises)
```

| Decisión | Valor | Por qué |
|---|---|---|
| Velas semanales | 12 velas = ~3 meses | En 3 meses buscamos una mirada de mediano plazo, y el detalle diario agrega ruido. Además lo sugirió el profesor |
| Ancho por vela | 6 px: cuerpo de 5 + 1 de separación | Con 5 px de cuerpo, una vela hueca tiene 3 px de interior blanco y se distingue de una rellena incluso con cuerpos chicos. Con 3 px de cuerpo (como en Jiang et al.) quedaría 1 solo píxel de interior. El píxel de separación evita que las velas se peguen |
| Mecha | 1 px, centrada | Marca el máximo y el mínimo de la semana sin tapar el cuerpo |
| Alto de precio | 51 filas | Cada fila representa ~2% del rango de la foto: alcanza para ver cuerpos, mechas y su posición relativa |
| Volumen | 12 filas abajo, gris (128), con su propia escala | Sigue la idea de Jiang et al. (volumen en la parte inferior). El gris lo distingue de las velas, y la escala con el máximo volumen de la foto hace que no use información de otras fotos |
| Tamaño total | 72 × 64 px | Es lo mínimo para dibujar 12 velas con exactitud. Una imagen chica implica una red chica, más rápida de entrenar y con menos riesgo de memorizar. Es una escala similar a las imágenes de 20 días de Jiang et al. (64 × 60) |
| Sin color | 1 canal: negro, gris y blanco | Si la vela sube o baja ya se ve por la forma (hueca o rellena). El color rojo/verde repetiría esa información y triplicaría la entrada (3 canales), con más parámetros y nada nuevo. El color es una convención para personas, no información para la red |
| Fondo blanco, velas negras | Convención clásica en blanco y negro | Para la red da igual (es solo invertir los valores). Elegimos lo que mejor se lee en el informe |
| Sin media móvil | — | Con 12 velas aporta poco, y es un cálculo del mismo precio que la red ya ve |
| Sin ejes, texto, fechas ni nombre de la empresa | — | La red solo tiene que ver el patrón. La empresa y la fecha quedan en el nombre del archivo y en el manifest, que la red no lee |
| Escala | Mín y máx de las mechas de las 12 velas | Usa solo información pasada. El techo no anticipa el futuro (etapa 13) |
| Dibujo | Píxel por píxel con numpy | Píxeles exactos y repetibles, sin bordes suavizados ni márgenes que agreguen grises sin información |
| Formato | PNG de 8 bits; valores 0, 128 y 255 | Al cargar para entrenar se divide por 255, y quedan en 0, 0,5 y 1, como pidió el profesor |

**¿Por qué 72×64 y no 180×180, como en el ejemplo de clase?** El 180×180 del ejemplo de perros y gatos sirve para llevar fotos reales de tamaños distintos a un tamaño común. Nuestras imágenes son dibujos generados por código, así que el tamaño sale de lo que hay que dibujar:

- **Alto de 64 px:** seguimos aproximadamente a Jiang, Kelly y Xiu (2023), cuyas imágenes de 20 días miden 64 px de alto.
- **Ancho de 72 px:** 12 velas × 6 px. Cada vela tiene un cuerpo de 5 px, con la mecha de 1 px en la columna central, y 1 px de separación con la siguiente.
- Llevarlas a 180×180 multiplicaría por 7 la cantidad de píxeles sin agregar información, y si lo hiciera Keras al cargarlas, borronearía los bordes. Por eso se cargan con `image_size=(64, 72)`, su tamaño real.

### 15.4 Formato de las carpetas

```
dataset/
  imagenes/
    cv1_2006-2009/    0/  1/
    cv2_2010-2013/    0/  1/
    cv3_2014-2017/    0/  1/
    cv4_2018-2022/    0/  1/
    test_2023-2026/   0/  1/
  imagenes.zip        ← la misma carpeta comprimida, para Colab
  manifest.csv        ← una fila por foto: ticker, empresa, sector, fecha_corte, bloque, ret_4sem, etiqueta, archivo, huella
  ejemplos.png        ← grilla para revisar a ojo
```

- **Nombre de cada archivo:** `TICKER_FECHA.png`, por ejemplo `AMZN_2018-04-13.png`. La fecha es el viernes del corte.
- **Carpetas `0/` y `1/`:** Keras (`image_dataset_from_directory`) toma la etiqueta del nombre de la carpeta. Es el formato que vimos en clase.
- **Una carpeta por bloque de años:** cada vuelta de la cross validation se arma juntando carpetas, sin copiar fotos.
- **Manifest:** permite rastrear cada foto (de qué empresa y fecha es, cuánto subió) y contar fotos por empresa, sector o bloque. La red no lo lee.
- **Zip:** leer miles de archivos chicos desde Drive en Colab es muy lento. Se descomprime en el disco de Colab al empezar y carga en segundos.
- **El dataset no va a GitHub:** pesa y se puede regenerar con el notebook. Vive en Drive, y GitHub guarda el código y la documentación.

### 15.5 Cross validation

**Los bloques:**

| Bloque | Contexto | Fechas de corte | Fotos | % de etiqueta 1 |
|---|---|---|---|---|
| cv1 2006–2009 | Crisis financiera | 13 | 1.001 | 11,8% |
| cv2 2010–2013 | Recuperación | 14 | 1.078 | 5,2% |
| cv3 2014–2017 | Mercado calmo | 13 | 1.001 | 11,1% |
| cv4 2018–2022 | COVID y suba de tasas | 16 | 1.232 | 9,6% |
| test 2023–2026 | Mercado alcista, boom IA | 12 | 924 | 21,2% |

**Por qué estos cortes:**

- Los 17 años de desarrollo (2006–2022) se dividen en 4 bloques de tamaño parecido (4, 4, 4 y 5 años), y cada uno cae en un contexto económico distinto.
- El test son los ~4 años más recientes: es "cortar las últimas velas", como propuso el profesor.

**Cómo se usa:**

| Vuelta | Train | Validación |
|---|---|---|
| 1 | cv2 + cv3 + cv4 | cv1 |
| 2 | cv1 + cv3 + cv4 | cv2 |
| 3 | cv1 + cv2 + cv4 | cv3 |
| 4 | cv1 + cv2 + cv3 | cv4 |
| Final | cv1 + cv2 + cv3 + cv4 | **test** (una sola vez) |

1. Las 4 vueltas sirven para decidir: cuántas épocas entrenar, qué arquitectura usar, qué corte de probabilidad usar para decir "comprar", y si el modelo B mejora al A. Cada foto de 2006–2022 se valida exactamente una vez.
2. Se informa el resultado de cada bloque por separado, para ver si el modelo funciona igual en una crisis que en un mercado calmo.
3. Con todo decidido, se entrena con los 4 bloques juntos y se evalúa **una sola vez** en el test. Ese es el resultado principal: entrenar con el pasado y predecir el futuro.

**Por qué así y no de otra forma:**

- **Por qué por bloques de años y no fotos al azar:** las acciones de una misma semana se mueven juntas (71% de las veces en la misma dirección). Si una semana quedara repartida entre train y validación, el modelo leería el mercado de esa semana en vez del patrón.
- **Por qué no hace falta margen entre bloques:** los cortes van cada 16 semanas (12 + 4). La primera foto de un bloque empieza después del horizonte de la última foto del bloque anterior, así que no hay velas compartidas en los bordes.
- **Por qué hay un test aparte:** en la CV algunas vueltas entrenan con años posteriores a los que validan (por ejemplo, la vuelta 1 valida 2006–2009 con datos de 2010–2022). Sirve para comparar y elegir, pero no simula el uso real. Por eso la pregunta "¿esto sirve para invertir?" se responde solo con el test.
- **Por qué no se toca el test durante el desarrollo:** si se probaran variantes contra el test, se elegiría la que mejor le va por casualidad, y el resultado quedaría inflado.
- **Diferencias de % de 1 entre bloques** (de 5% a 21%): cada bloque se evalúa contra su propia proporción de 1, y se entrena con pesos por clase.

---

## Etapa 16 — Sacamos el volumen de las imágenes

**Qué planteamos.** Las imágenes tenían el volumen semanal como barras grises en las 12 filas de abajo (ver 15.3). Decidimos sacarlo.

**Decisión.** La imagen muestra **solo las velas**. Los 64 px de alto se usan para el precio, y los píxeles quedan en dos valores: negro y blanco.

**Por qué.**

- Nuestra pregunta es si **la ubicación y la forma de las velas** anticipan una suba. El volumen es otra fuente de información que no buscamos estudiar.
- Puede agregar ruido: en una imagen chica, las barras de volumen compiten con las velas por la atención de la red, y con ~5.000 fotos conviene que el modelo se concentre en una sola cosa.
- Las velas ganan resolución vertical: de 51 a 64 filas de precio, así que cada fila representa ~1,6% del rango de la foto en vez de ~2%.
- La imagen queda más simple y fácil de explicar: blanco y negro, sin grises.

**Por qué no la otra opción.** Jiang et al. sí incluyen el volumen. Lo dejamos como posible extensión (comparar con y sin volumen) si sobra tiempo, pero no forma parte del diseño principal.

**Efecto en el dataset:** la cantidad de fotos (5.236) y las etiquetas no cambian, porque el volumen no interviene en la etiqueta. Se volvió a correr el notebook y todos los chequeos pasan.

---

## Etapa 17 — El dataset arranca en 2006

**Qué planteamos.** La primera foto usaba velas de fines de 2005 (las 12 semanas anteriores al primer corte de 2006). No hacía falta: preferimos que el dataset arranque en 2006 y que **la primera foto sean las primeras 12 velas de 2006**.

**Decisión.**

- Las velas semanales se bajan desde enero de 2006. La primera foto corta el 24/03/2006, y desde ahí sigue un corte cada 16 semanas hasta el 19/06/2026.
- **2005 se sigue usando solo para elegir las empresas** (volumen negociado). Así la selección no usa información del período estudiado. Esas velas no entran a ninguna foto.
- Nuevo chequeo automático en el notebook: ninguna foto usa velas anteriores a 2006.

**Resultado** (77 empresas, 67 fechas de corte, 5.159 fotos, ninguna descartada, todos los chequeos pasan):

| Bloque | Fechas | Fotos | % de etiqueta 1 |
|---|---|---|---|
| cv1 2006–2009 | 13 | 1.001 | 11,7% |
| cv2 2010–2013 | 13 | 1.001 | 16,0% |
| cv3 2014–2017 | 13 | 1.001 | 10,5% |
| cv4 2018–2022 | 16 | 1.232 | 19,2% |
| test 2023–2026 | 12 | 924 | 10,4% |

**Lo que aprendimos con este cambio.** Al correr los cortes unas semanas, la proporción de 1 de algunos bloques cambió mucho: el test pasó de 21% a 10%, y cv2 de 5% a 16%. La causa es que las 77 empresas comparten fecha de corte, así que **cada bloque son solo 12 a 16 "momentos de mercado"**. La proporción de 1 por fecha va de 0% a 75%: si en una fecha el mercado subió fuerte, muchas empresas son 1 a la vez.

**Consecuencias para la evaluación.**

- Los intervalos de confianza se calculan **remuestreando fechas de corte, no fotos sueltas**, porque las fotos de una misma fecha no son independientes.
- Cada bloque se compara siempre contra su propia proporción de 1.
- **Idea para más adelante:** repetir el armado con la grilla de cortes corrida algunas semanas y ver si las conclusiones se mantienen.

---

## Etapa 18 — Cortes desfasados por empresa

**Qué planteamos.** En la etapa 17 vimos que, con las 77 empresas cortadas en las mismas fechas, cada bloque tenía solo 12 a 16 "momentos de mercado". Por eso la proporción de 1 de un bloque dependía mucho de qué semanas caían los cortes. Queríamos que las fechas no fueran las mismas para todas, **sin que ninguna foto se repita ni se superponga**.

**Decisión.**

- **Desfase por empresa:** cada empresa arranca en una semana distinta, entre 0 y 15 semanas. Los desfases se reparten parejo (~5 empresas por desfase) y al azar con semilla fija, así el resultado es reproducible.
- **Dentro de cada empresa:** sigue habiendo un corte cada 16 semanas (12 + 4), así que sus fotos nunca comparten velas.
- **Purga en los bordes:** cada foto va al bloque que contiene toda su ventana (12 velas + 4 de horizonte). Las que cruzan el borde entre dos bloques se descartan.
- No hizo falta usar velas de 2005: el dataset sigue arrancando en 2006.

**Por qué la purga.** Con fechas distintas por empresa, una foto de train podría tener su horizonte en enero de 2010 mientras una foto de validación de otra empresa mira esas mismas semanas. Como las acciones se mueven juntas, la etiqueta de train delataría lo que pasó en validación. Al descartar las fotos que cruzan un borde, ningún período de tiempo queda compartido entre bloques.

**Por qué esto no repite fotos.** Fotos de empresas distintas son imágenes distintas aunque se superpongan en el tiempo. Fotos de la misma empresa nunca comparten velas. El notebook lo verifica: no hay dos fotos con la misma empresa y fecha, ni fotos superpuestas de una misma empresa, ni imágenes idénticas (huella), y ningún bloque comparte semanas con el siguiente.

**Resultado** (4.871 fotos; 288 purgadas, ~6%; todos los chequeos pasan):

| Bloque | Semanas de corte distintas | Fotos | % de etiqueta 1 |
|---|---|---|---|
| cv1 2006–2009 | 193 | 929 | 17,3% |
| cv2 2010–2013 | 194 | 934 | 10,5% |
| cv3 2014–2017 | 194 | 934 | 9,5% |
| cv4 2018–2022 | 246 | 1.185 | 16,1% |
| test 2023–2026 | 185 | 889 | 16,4% |

**Comprobación de estabilidad.** Repetimos el armado con otro reparto de desfases (semilla 1), y la proporción de 1 de cada bloque cambió como mucho 3,4 puntos. Antes, correr la grilla común unas semanas la movía más de 10 puntos (el test pasó de 21% a 10%). Los bloques ahora reflejan el período y no las semanas puntuales del corte.

**Lo que sigue igual:** las fotos de semanas cercanas siguen correlacionadas aunque sean de empresas distintas. Por eso los intervalos de confianza se calculan remuestreando semanas, no fotos sueltas.

## Etapa 19 — Arquitectura del modelo A (propuesta, sin correr todavía)

**Qué planteamos.** Cómo armar la CNN: cuántos receptive fields y de qué tamaño, cuántas capas, qué salida, y si conviene una red preentrenada. Revisamos el material de clase (flags.py, Chollet cap. 5, la teórica) y los papers (Jiang, Kelly y Xiu; Chen y Tsai).

**Primera idea, descartada por compleja.** Comparar cinco familias de red y después la profundidad y la salida sobre la ganadora. Eran muchas variantes para ~3.000 fotos por vuelta, y se volvía difícil de explicar.

**Decisión.** Dos arquitecturas, detalladas en [arquitectura.md](arquitectura.md):

1. **CNN propia, al estilo Jiang et al.:**
    - Conv + BatchNorm + LeakyReLU, con kernel cuadrado. Por ahora se usa solo 3×3, el más chico. El 5×5 (con 3 bloques, su receptive field cubre 2 velas completas) queda para más adelante. El 5×3 del paper se descartó: allá un día mide 3 px y acá una vela mide 6. El 4×4, porque no tiene píxel central.
    - MaxPool 2×1: achica solo el precio, el tiempo queda entero, así la red sigue ubicando la última vela.
    - 3 bloques para 12 velas y 2 para 6 velas, como hace el paper con la ventana corta.
2. **VGG16 preentrenada y congelada**, la vista en clase.

**Fijo, con su porqué:**

- **Salida:** sigmoid con 1 neurona.
- **Desbalance:** pesos por clase.
- **Sin data augmentation:** los flips invierten el tiempo o la dirección, y el zoom rompe la escala mín–máx.
- **Píxeles invertidos:** el padding con ceros se lee como fondo.
- **Early stopping** con semanas apartadas del train, no con el bloque de validación.
- **3 semillas** por modelo.

**Cómo se decide.** VGG16 se elige solo si le gana a la propia por más de un error estándar en la CV. La propia se corre en los tres datasets (12-4 b/n, color y 6-2 b/n) y VGG16 solo en los de 12 velas, más un control con etiquetas mezcladas.

**Problema encontrado en los datos (29/11).** El dataset de color en Drive tenía 23 empresas y 1.456 fotos, en lugar de 77 y 4.871: Yahoo rechazó 479 descargas y el notebook 01c siguió con las que quedaron. Ninguna de sus fotos coincide con las de b/n. Desde entonces, el notebook 03 revisa los datasets y saltea los que no cumplen.

**Corrección de 01c.** Ya no vuelve a elegir las empresas: redibuja en color las fotos del manifest de b/n, con sus mismas etiquetas. Reintenta las descargas, y publica en Drive solo si pasan todos los chequeos. En la primera corrida, volver a dibujar con datos recién bajados reprodujo idénticas el 97,7% de las fotos b/n (se exigía 99%), así que ahora se pinta la propia imagen b/n: la geometría es la misma por construcción y Yahoo solo define la dirección de las velas con cuerpo de 1 o 2 px, que en b/n no se distingue (11,4% de las velas; aparecen en el 75% de las fotos). **Corrido el 29/11:** 77 empresas y 4.871 fotos. Se comparó con b/n foto por foto: mismas filas del manifest, misma forma píxel por píxel en las 4.871, y la dirección de Yahoo coincidió en las 51.772 velas que se pueden comparar.

**Resultado:** pendiente de correr [modelo_1_cnn_12velas_bn.ipynb](../notebooks/modelo_1_cnn_12velas_bn.ipynb).

---

## Etapa 20 — Arquitectura acordada del modelo A

**Qué planteamos.** La etapa 19 dejó una propuesta de arquitectura. La revisamos punto por punto (kernel, receptive field, pooling, bloques, parte densa y entrenamiento) contrastándola con el material de clase sobre overfitting, regularizadores y dropout, y acordamos la versión final en el equipo.

**Decisión.**

| Elemento | Etapa 19 | Acordado | Por qué el cambio (o por qué se mantiene) |
|---|---|---|---|
| Kernel | 3×3 | 3×3 | Se mantiene: es el estándar, y dos capas de 3×3 ven lo mismo que una de 5×5 con menos pesos |
| Bloques | 3 (12 velas) / 2 (6 velas) | 3 / 2 | Se mantiene: con 3 bloques, el mapa final de 8×9 conserva el orden de las velas; la ventana corta usa una red más chica, como Jiang et al. |
| Pooling | Max 2×1 (solo alto) | **Max 2×2** | No nos parece malo que se mezclen velas vecinas: así la red puede encontrar patrones a su manera. El orden temporal lo conserva el Flatten del final |
| Capas convolucionales | Conv + BatchNorm + LeakyReLU | **Conv + ReLU** | Más simple y coherente con lo visto en clase |
| Parte densa | Sin capa oculta | **Dense 64 (ReLU)** | Una capa que combine los rasgos que extraen las convoluciones. Más capas sumarían pesos sin aportar, con pocas fotos |
| Dropout | 0,5 | **0,3, uno solo** | El material de clase recomienda dropouts no muy grandes |
| Regularizadores L1/L2 | No | No | Combinados con dropout se interfieren: los dos intentan apagar neuronas |
| Early stopping | Sí | **No** | Entrenamos siempre 30 épocas y miramos la curva por época. La cantidad del modelo final se elige donde el AUC de validación deja de mejorar, antes de que se separen train y validación |
| Pesos por clase | Sí | **No (primera prueba)** | Queremos ver primero cómo se comporta sin corregir el desbalance. Queda la opción de activarlos para comparar. No son un regularizador: cambian cuánto pesa cada tipo de error, no los pesos de la red |
| Semillas | 3 | **5** | Para separar mejor una diferencia real del azar. Se sube a 10 si la variación entre semillas es comparable a las diferencias entre modelos |
| Learning rate | 0,0001 | **0,001** | El valor por defecto de Adam |
| Decisión de "comprar" | — | **Probabilidad ≥ 0,7** | La red devuelve una probabilidad; el corte la convierte en una decisión. Lo fijamos antes de correr. No es un intervalo de confianza: el intervalo mide la incertidumbre de una métrica, como el AUC |
| VGG16 preentrenada | Comparación | Comparación aparte, con la misma parte densa | Así solo cambia el tronco |
| Píxeles invertidos | Sí | Sí | No cambia el dibujo (velas huecas y rellenas, o verdes y rojas): solo carga la tinta como 1 y el fondo como 0, para que el padding con ceros se lea como fondo |
| Dataset de color | Corregido | Se mantiene | Pinta las mismas fotos del b/n: mismas fotos, etiquetas y formas |

**Normalización.** Los PNG guardan cada píxel de 0 a 255, y se dividen por 255 para que queden entre 0 y 1, como pidió el profesor: la red aprende mejor con valores chicos. Es un número fijo, así que no usa datos y no genera leakage.

**Cómo se implementó.** En ese momento, con dos módulos de Python aparte (`modelos.py` con las arquitecturas y `evaluacion.py` con la CV sin early stopping, la curva por época y el corte de 0,7) que importaba `notebooks/modelo_1_cnn_12velas_bn.ipynb`. La lógica del entrenamiento se probó con un modelo simulado. Después todo pasó a un solo notebook y esos módulos se eliminaron; quedan en el historial de git.

**Orden de las corridas.** Se empieza por el modelo 1 (CNN propia 3×3 en 12 velas b/n) con su control de etiquetas mezcladas. Los demás se activan después, con `CORRER` en el notebook 03. Se sacaron del repo los notebooks 02, 04 y 05, que eran plantillas vacías.

**Nombres.** Los notebooks pasaron a llamarse por su contenido: 01 → `dataset_12velas_bn`, 01b → `dataset_6velas_bn`, 01c → `dataset_12velas_color` y 03 → `modelo_1_cnn_12velas_bn`. En las etapas anteriores se los nombra por su número.

**Resultado:** pendiente de correr [modelo_1_cnn_12velas_bn.ipynb](../notebooks/modelo_1_cnn_12velas_bn.ipynb).

## Etapa 21 — Primera corrida del modelo 1 (12 velas b/n)

**Resultado.** AUC de validación 0,547 / 0,562 / 0,583 / 0,610 en las 4 vueltas: promedio 0,576 (error estándar 0,014), en la época 2. Con la época elegida sin mirar la vuelta evaluada da 0,573. Después de la época 3 sobreajusta. Con el corte de 0,7 no se eligió ninguna foto.

**Control.** Dio 0,456 y no 0,5. El control estaba mal diseñado: usaba una sola mezcla de etiquetas para las 5 semillas, así que eran casi el mismo experimento repetido. No permite concluir nada. Se rehace con 20 mezclas distintas.

**Referencias simples** (calculadas aparte sobre las mismas fotos, con el sentido de cada regla elegido en las otras 3 vueltas): tendencia de las 12 semanas 0,587, posición del último cierre 0,584, saber solo qué empresa es (proporción de 1 de la empresa en las otras vueltas, sin ver la foto) 0,608. **La red no le gana a estas reglas.** Se probaron también la tendencia de 3 semanas (0,544) y el tamaño medio de las velas (0,459).

## Etapa 22 — Notebook del modelo simplificado

- **Código:** el modelo 1 quedó en un solo notebook, al estilo de flags.py. La arquitectura y el entrenamiento no cambian.
- **Se sacó el control de etiquetas mezcladas:** mezclar solo las etiquetas de train no detecta fotos ni semanas compartidas entre train y validación. Eso lo revisan los chequeos del dataset.
- **Se sacaron del notebook las reglas simples** y la tabla de "compras" con el corte de 0,7: se miran la pérdida y el AUC de train y validación.
- **Semillas:** de 5 a 3, para que la corrida sea más rápida.

## Etapa 23 — Corrida en los tres datasets: hallazgos para la presentación

**Resultado de la corrida** (`modelo_1_cnn_12velas_bn.ipynb` en Drive, 30/11). Arquitectura de nuestras iteraciones: filtros 8/16/32, kernel 3×3, dropout 0,5, densa de 16, 3 semillas.

| Dataset | cv1 | cv2 | cv3 | cv4 | Promedio | Mejor época |
|---|---|---|---|---|---|---|
| 12 velas b/n | 0,544 | 0,549 | 0,582 | 0,600 | 0,569 | 5 |
| 12 velas color | 0,547 | 0,545 | 0,589 | 0,600 | 0,570 | 3 |
| 6 velas b/n | 0,596 | 0,551 | 0,594 | 0,572 | 0,578 | 3 |

![Curvas 12 velas b/n](img/curvas_12velas_bn.png)

- **Sobreajuste temprano.** La pérdida de validación queda plana desde la época 1 y después sube, mientras el AUC de train llega a 0,9. Lo poco que hay se aprende en 3 a 5 épocas; después la red memoriza las fotos de train.
- **Como probabilidad, no informa más que la proporción de 1.** La pérdida de validación en la mejor época (0,398) es la misma que daría predecir siempre 13,5% (0,396). Lo que la red tiene es un poco de capacidad de ordenar las fotos, que es lo que mide el AUC. Sus probabilidades quedan entre 0,05 y 0,23, por eso con un corte de 0,7 nunca diría "sube".
- **Precisión.** Con 12 velas, de las 1.263 fotos en las que dijo "sube", subieron 222 (17,6%), contra 13,5% al azar. Con 6 velas, 7,0% contra 6,6%: prácticamente nada.

### Hallazgo 1 — Una regla simple de "rebote" logra lo mismo que la CNN

Regla: **si la acción bajó, es más probable que rebote**. Se mide con un solo número de la foto, la altura del último cierre dentro del rango de la foto (más abajo, más probable el 1), sin entrenar nada. AUC por bloque, sobre las mismas fotos:

| | cv1 | cv2 | cv3 | cv4 | Promedio |
|---|---|---|---|---|---|
| Posición del último cierre | 0,558 | 0,584 | 0,566 | 0,630 | **0,585** |
| Cuánto bajó en las 12 semanas | 0,574 | 0,581 | 0,581 | 0,612 | **0,587** |
| CNN 12 velas b/n | 0,544 | 0,549 | 0,582 | 0,600 | **0,569** |

La regla le gana o empata a la red en todos los bloques, y su dirección es la misma en los cuatro. El Grad-CAM muestra que la red aprendió eso mismo (hallazgo 3).

**Para la presentación.** Como planteó el profesor, que no dé bien también es un resultado. Con las herramientas que usamos (una CNN chica, solo la foto de las velas), el problema no se resuelve, y una regla de una línea llega a las mismas métricas. Hay dos explicaciones posibles para la regla, y conviene decir cuál es: **reversión** (las que cayeron tienden a rebotar un poco) o **volatilidad** (las que acaban de caer fuerte son las más volátiles, y con un umbral fijo de 8% cruzan más seguido el +8%, y también el −8%). Para separarlas: ver si la misma regla predice también "baja 8% o más" (`ret_4sem` del manifest).

### Hallazgo 2 — Los errores son el ruido propio del mercado, no el modelo "viendo mal"

![Grad-CAM aciertos](img/gradcam_aciertos_12velas_bn.png)
![Grad-CAM errores](img/gradcam_errores_12velas_bn.png)

Rojo empuja hacia "sube" y azul hacia "no sube". Las fotos son de cv4, que el modelo no vio.

- **Falsos positivos** (dijo sube y no subió): son iguales a los aciertos. Misma caída y mismo piso, y el mapa resalta los mismos lugares. El modelo aplicó su regla y esta vez no hubo rebote. **La misma foto puede tener futuros distintos**, y por eso la precisión ronda el 18%.
- **Falsos negativos** (dijo no sube y subió): acciones que ya venían subiendo y siguieron, por momentum o por una noticia. Con lo que muestra la foto no hay forma de verlo venir.

### Hallazgo 3 — El modelo mira dónde está el vacío

- **Aciertos de "sube":** el rojo está en las velas altas del principio. El modelo mira "de qué tan arriba venía".
- **Aciertos de "no sube":** el azul está en las últimas velas, arriba a la derecha: "ya subió, está en el techo".
- **Con 6 velas:** el rojo cae sobre la última vela negra grande, o sea "cayó fuerte la última semana, entonces rebota" (la reversión de corto plazo, Jegadeesh 1990).
- **El fondo blanco también tiene peso** (el patrón cuadriculado). El modelo usa dónde no hay velas, es decir, la altura de las velas dentro de la foto. Es la misma información que usa la regla del hallazgo 1.

### Hallazgo 4 — Color contra blanco y negro

El color no cambia el resultado (AUC 0,570 contra 0,569) y tarda lo mismo (unos 4 minutos cada uno). Tiene sentido:

- El color no agrega información: verde y rojo dicen lo mismo que hueca y rellena.
- Solo la primera capa tiene más pesos (224 contra 80, sobre 42.785 en total), y en GPU el tiempo lo dominan otras cosas.

**Conclusión:** el blanco y negro se justifica porque es más simple y no pierde información, no por velocidad. La única diferencia de costo es que las imágenes ocupan 3 canales en memoria.

### Ajustes al notebook (`modelo_1_cnn_12velas_bn_v2.ipynb`)

Cambios respecto de `modelo_1_cnn_12velas_bn.ipynb` (la corrida del 30/11). **No cambian** los datos, la arquitectura (filtros 8/16/32, kernel 3×3, dropout 0,5, densa de 16), el entrenamiento (30 épocas, Adam 0,001, batch 64, 3 semillas), la elección de la época, las métricas, las curvas ni el Grad-CAM.

| # | Qué | Antes | Ahora | Afecta a |
|---|---|---|---|---|
| 1 | Corte para decir "sube" | 0,135 (12 velas) y 0,066 (6 velas), calculados con todos los bloques, incluido el de validación | **0,5 fijo** para los tres datasets (`CORTE`): 0,5 o más es un 1, menos es un 0 | Matriz de confusión, precisión y recall de "sube", qué fotos cuentan como acierto o error en el Grad-CAM |
| 2 | Minutos de entrenamiento | No se medían | Columna `minutos` en la tabla de AUC | Comparación color contra b/n |

**Qué se puede comparar con la corrida anterior.**
- **Tabla de AUC y curvas:** tienen que dar lo mismo que antes (o casi: en GPU, con la misma semilla, puede variar en el tercer decimal).
- **Matriz y reporte:** ya salían de un solo modelo con la semilla 0, así que solo cambia el corte (de 0,135 a 0,5). Con 0,5 es esperable que la red casi nunca diga "sube", porque en la corrida anterior sus probabilidades no pasaron de 0,23.

**Por qué el corte vuelve, y por qué 0,5.** La red devuelve una probabilidad, y para armar la matriz de confusión (falsos positivos y negativos) hace falta convertirla en "sube / no sube". Bajamos el corte de 0,7 a 0,5. No lo bajamos hasta donde llega la red (0,23): si la red no dice que sí con al menos 50% de probabilidad, no dice que sí.

**Semillas.** La red arranca con pesos al azar y ve las fotos en orden al azar, así que dos corridas iguales dan resultados algo distintos. La semilla fija ese azar para que la corrida se pueda repetir y dé lo mismo. Usamos 3 y **promediamos el AUC**: cada semilla da un AUC algo distinto, y el promedio estima qué tan buena es la arquitectura, no una corrida con suerte. Sacarlas no elimina el azar, solo hace que los números no se puedan reproducir. Con una sola no sabríamos si una diferencia es real; por ejemplo, color contra b/n difiere en 0,001, muy por debajo de lo que puede variar entre semillas. No se promedian las probabilidades de los 3 modelos, porque eso arma un modelo distinto (un "comité" de redes); la matriz y el Grad-CAM salen de un solo modelo, con la semilla 0. Probamos con una sola semilla y volvimos a 3.

**Descartado.** Probamos y sacamos un intervalo de confianza por bootstrap, el promedio de la probabilidad de las semillas y una tabla de métricas por bloque, para mantener el notebook simple.

**Elección de la época.** Elegir la época con la curva de validación y reportar el AUC de esa misma época infla un poco el resultado. Como la curva es suave cerca del pico, el efecto es chico. El número limpio va a ser el del test, que se usa una sola vez.

**Resultado:** pendiente de correr `modelo_1_cnn_12velas_bn_v2.ipynb` en Colab.

## Etapa 24 — Cambiar la ventana sin cambiar la pregunta

**Qué pasó.** El dataset de 6 velas servía para probar si la red necesita ver 3 meses o le alcanza con 1,5. Pero, además de la ventana, cambiaba otras cosas: predecía a 2 semanas en vez de 4, cortaba cada 8 semanas en vez de 16 y tenía muchos menos 1 (de 3% a 9% por bloque, contra 9,5% a 17,3%). Subir 8% en 2 semanas es mucho más raro que en 4. Sin darnos cuenta, estábamos respondiendo **otra pregunta**, y su AUC no se podía comparar con el de 12 velas: no se sabía si la diferencia venía de mirar menos velas o de predecir otra cosa.

**Aprendizaje.** Cambiar la ventana parecía un solo cambio, pero arrastraba la pregunta con él. Fue difícil de ver porque el notebook corría bien, los chequeos pasaban y el AUC daba parecido (0,578). Solo apareció al preguntarnos qué significa un 1 en cada dataset. Para comparar una decisión de diseño hay que mantener fija la pregunta (horizonte, umbral, empresas y fechas) y cambiar una sola cosa por vez.

**Opciones que evaluamos.**
- **6 velas que predicen 4 semanas (elegida):** cambia solo cuánto pasado ve la red. La pregunta es la misma.
- **Más velas (por ejemplo 24) que predicen 4:** válida, pero obliga a cambiar el ancho de la foto o de las velas, que es un segundo cambio. Queda para más adelante.
- **12 velas con empresas más volátiles:** sube la proporción de 1, pero cambia el universo de la pregunta, y elegir empresas por volatilidad exige usar solo datos anteriores a 2006 para no mirar el futuro.
- **12 velas que predicen 8% en 6 semanas:** más 1, pero cambia la pregunta (dice 4 semanas). Si el AUC mejora, no sabríamos si la red aprende mejor o si la pregunta es más fácil.

**Qué hicimos.**
- Eliminamos el dataset 6-2 (`dataset_6velas_bn.ipynb` sale del repositorio; la carpeta `6-2 blanco y negro` se borra a mano en Drive).
- Nuevo `dataset_6velas_4sem_bn.ipynb`: 6 velas de foto, 4 semanas de horizonte, 8% de umbral. Usa **los mismos cortes que el dataset de 12 velas**: misma semilla de desfase, un corte cada 16 semanas, y la purga y los datos faltantes se revisan con las 12 velas anteriores al corte. Así las fotos son las mismas empresas y fechas, con la misma etiqueta. Solo cambia cuántas velas se dibujan (foto de 64×36). Guarda en `Datasets velas/6-4 blanco y negro`.
- Corrido con datos reales: 4.871 fotos, 288 purgadas, los mismos % de 1 por bloque que 12 velas, y un chequeo nuevo que lo compara con el manifest de 12 velas: 4.871 fotos en los dos, 4.871 con la misma etiqueta.
- El modelo va en el mismo notebook del modelo 1, que ahora parte de la versión 3 (`modelo_1_cnn_12velas_bn_v3_pesos.ipynb`: filtros 4/8/16, pesos por clase, 3 semillas, 30 épocas, corte 0,5). Es esa versión sin cambios, más una sección que entrena con el dataset 6-4 (`6-4 blanco y negro`, foto de 64×36). Usa 2 bloques convolucionales, como antes con 6 velas: la foto es la mitad de ancha y así no queda de 4 px de ancho después del tercer pool. Las métricas y el Grad-CAM de 6 velas ahora usan el dataset 6-4.

**Resultado:** pendiente de correr en Colab. Como las fotos y etiquetas son las mismas, la comparación con 12 velas es directa, bloque por bloque.

**Cuidado al comparar 6 con 12 velas.** Además de las velas, cambia la cantidad de bloques (2 contra 3). Para separar los dos efectos, se puede correr también 6 velas con 3 bloques como control.

---

## Pendiente para la presentación final

- **Comparar con el S&P 500 y el desvío estándar.** Originalmente queríamos comparar con el S&P 500 y con el desvío estándar, para ver si una suba era relevante (ver etapa 4: umbral de +1 desvío, y la "vara natural" de comprar el índice sin mirar). Contar por qué lo dejamos y con qué nos quedamos (8% fijo).
- **Por qué el S&P 500.** Es el mercado más estándar y más conocido: lo primero que miraría alguien que empieza a invertir. Por eso sirve como base o punto de comparación.
- **Por qué MaxPool 2×2 y no 2×1.** Jiang et al. (el texto que usamos de benchmark) usan 2×1: achican solo el alto para que no se mezcle la información de velas vecinas. Nosotros elegimos 2×2 para probar qué pasa si se mezclan. No creemos que mezclar velas vecinas sea un problema, y la red puede "pensar" distinto que nosotros: tal vez encuentre algo que a simple vista no vemos. El orden de las velas lo sigue conservando el Flatten (ver etapa 20). Hoy está en una fila de la slide de la arquitectura acordada; hay que contarlo con más detalle.
- **Muchos falsos positivos.** En la corrida de `modelo_1_cnn_12velas_bn_v5` (filtros 8/16/32, **densa de 4**, dropout 0,5, pesos por clase) la red dice "sube" en ~1.780 de 3.982 fotos de validación y acierta solo en ~300: 12 velas b/n 1.487 falsos positivos (precisión 16,8%), color 1.079 (17,9%), 6 velas 1.501 (15,7%), contra 13,5% de azar. Para nosotros es el error más caro: quien se guía por un "sube" equivocado pierde plata, mientras que un falso negativo es solo una oportunidad que no se aprovechó. Los pesos por clase empujan las probabilidades hacia arriba: suben el recall de "sube" a costa de más falsos positivos. El AUC no cambia con el corte; los falsos positivos sí.
- **Tiempos de entrenamiento.** Mostrar los minutos de cada corrida junto con el AUC: además de que las métricas no mejoraron de forma importante entre modelos, los tiempos tampoco cambian mucho. Por ejemplo, en la v5 (densa de 4): 4,4 min en 12 velas b/n, 4,9 en color y 4,1 en 6 velas (12 entrenamientos cada uno: 4 bloques × 3 semillas). En las corridas anteriores, unos 4 minutos cada una.
