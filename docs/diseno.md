# Diseño de la investigación

Versión final, con cómo cambió cada decisión. El porqué de cada cambio está en [bitacora.md](bitacora.md), el control de leakage en [flujo_datos.md](flujo_datos.md) y la red en [arquitectura.md](arquitectura.md).

## Pregunta

> **¿Puede una red convolutiva que ve 12 velas semanales (~3 meses) de una acción del S&P 500 anticipar si en las 4 semanas siguientes (~1 mes) subirá un 8% o más, acertando más seguido que si eligiera al azar?**

- **Etiqueta:** 1 si Close(semana t+4) / Close(semana t) − 1 ≥ 8%; si no, 0. El 0 incluye "subió menos", "quedó igual" y "bajó".
- **Mejor que el azar:** AUC mayor a 0,5 y precisión mayor a la proporción de 1 del período evaluado (lo que acertaría alguien eligiendo fotos al azar).

| Elemento | Primera versión | Final | Por qué cambió |
|---|---|---|---|
| Velas de la foto | 60 diarias (~3 meses) | 12 semanales (~3 meses) | Misma mirada con menos ruido diario; lo sugirió el profesor |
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

## Datasets

| Dataset | Qué cambia respecto del principal | Para qué |
|---|---|---|
| 12-4 blanco y negro | — (principal) | La pregunta |
| 12-4 color | Velas verdes y rojas, mismas fotos y etiquetas | ¿El blanco y negro pierde información? |
| 6-4 blanco y negro | Se dibujan solo las últimas 6 velas, mismas fotos y etiquetas | ¿Hacen falta 3 meses de historia? |
| ~~6-2 blanco y negro~~ | Predecía a 2 semanas | Descartado: cambiaba la pregunta, no solo la ventana |

| Bloque | Rol | Fechas de corte distintas | Fotos | % de etiqueta 1 |
|---|---|---|---|---|
| cv1 2006–2009 | Cross validation | 193 | 929 | 17,3% |
| cv2 2010–2013 | Cross validation | 194 | 934 | 10,5% |
| cv3 2014–2017 | Cross validation | 194 | 934 | 9,5% |
| cv4 2018–2022 | Cross validation | 246 | 1.185 | 16,1% |
| test 2023–2026 | Test final | 185 | 889 | 16,4% |
| **Total** | | | **4.871** | |

En Drive, cada dataset está en `Datasets velas/<nombre>/` con `imagenes.zip` (fotos en `imagenes/<bloque>/<0|1>/`), `manifest.csv` y `ejemplos.png`.

## Evaluación

- **Cross validation (2006–2022):** 4 vueltas; en cada una, un bloque valida y los otros 3 entrenan. Sirve para elegir épocas y comparar cambios de a uno. En algunas vueltas se entrena con años posteriores a los que se validan, así que no responde "¿sirve para invertir?".
- **Test final (2023–2026):** se entrena con todo 2006–2022 y se evalúa una sola vez. Es el resultado principal. La primera idea era repartir fotos al azar entre train y test, pero las acciones de una misma semana van para el mismo lado el 71% de las veces: el modelo leería el mercado de esa semana.
- **Métricas:** AUC (promedio de 3 semillas), matriz de confusión, precisión y recall de "sube" con corte 0,5, y minutos de entrenamiento. No se usa accuracy: decir siempre "no sube" acierta ~86%.
- **Desbalance:** entre 9,5% y 17,3% de etiquetas 1 según el bloque. Se entrena con pesos por clase (la primera prueba fue sin pesos).

## Benchmark

| Tipo | Referencia |
|---|---|
| Interno | Azar (AUC 0,5) · proporción de 1 del período (13,5% en validación, 16,4% en test) · decir siempre "no sube" |
| Externo | Jiang, Kelly y Xiu (2023): CNN sobre gráficos de acciones de EE.UU., señal modesta, con train y validación separados al azar · réplica de BSIC (2026): AUC 0,517 con 20 acciones grandes y partición por tiempo |

**Expectativa:** un AUC entre 0,50 y 0,55. Si daba 0,70 o más, primero se buscaba leakage.

## Resultado

| Dataset | AUC validación | AUC test |
|---|---|---|
| 12 velas b/n | 0,576 | 0,516 |
| 12 velas color | 0,579 | 0,518 |
| 6 velas b/n | 0,554 | 0,509 |

En validación la red le gana al azar por poco; en el test queda prácticamente en el azar, igual que la réplica de BSIC. Más de 10 cambios de a uno dejaron el AUC de validación entre 0,567 y 0,580.

## Limitaciones

- **Sesgo de supervivencia:** solo entran empresas que hoy siguen en el índice. Faltan las que quebraron (Lehman en 2008, SVB en 2023), cuyas fotos serían 0.
- **Umbral fijo de 8%:** favorece a las acciones volátiles, y la foto normalizada no muestra esa diferencia.
- **Correlación con el mercado:** las fotos de semanas cercanas no son independientes, aunque sean de empresas distintas.
- **Test en un solo contexto:** 2023–2026 fue un mercado alcista.
- **Validez externa:** los resultados valen para acciones grandes de EE.UU. entre 2006 y 2026.

## Próximos pasos

Salida multiclase, suba relativa al S&P 500 o a la volatilidad de la acción, max pooling de 2×1, sumar una foto de corto plazo en otra rama de la red (el experimento que propuso el profesor) y ver si la red también anticipa caídas de 8%.
