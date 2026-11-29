# Diseño de la investigación

Versión vigente (simplificada). Cómo llegamos a cada decisión está en [bitacora.md](bitacora.md), y el control de leakage en [flujo_datos.md](flujo_datos.md).

## Pregunta

> **¿Puede una red convolutiva que ve 12 velas semanales (~3 meses) de una acción anticipar si en las 4 semanas siguientes (~1 mes) subirá un 8% o más, acertando más seguido que si eligiera al azar?**

- **Etiqueta:** 1 si Close(semana t+4) / Close(semana t) − 1 ≥ 8%; si no, 0. El 0 incluye "subió menos", "quedó igual" y "bajó".
- **Mejor que el azar** se mide de dos formas:
    - AUC mayor a 0,5.
    - Precisión mayor a la proporción de 1 del período evaluado. La precisión es: de las veces que la red dice "sube 8%", cuántas efectivamente subieron. La proporción de 1 es lo que acertaría alguien eligiendo fotos al azar.

**Test secundario** (el experimento que propuso el profesor): ¿mejora la predicción si la red además ve en detalle las últimas velas diarias?

- Mismas fotos, etiquetas, particiones y entrenamiento.
- Solo se agrega una segunda entrada con la foto de corto plazo, usando la API Functional de Keras.

## Universo y datos

- **77 empresas:** las 7 de mayor volumen negociado en dólares en 2005 de cada uno de los 11 sectores GICS, tomadas de los miembros actuales del S&P 500. Se usa una sola clase de acción por empresa.
- **Justificación:**
    - El usuario del modelo es un inversor sin conocimientos de finanzas, que empieza por las empresas grandes y conocidas.
    - 7 por sector da variedad sin que domine ninguna industria.
    - Medir el volumen en 2005 evita usar información del período de estudio.
- **Datos:** velas semanales ajustadas de `yfinance`, de 2006 a octubre de 2026. Ninguna vela de 2005 entra al dataset: 2005 solo se usa para medir el volumen al elegir las empresas. Cada vela lleva la fecha del viernes en que cierra.

## Fotos

- **Cortes cada 16 semanas por empresa** (12 de foto + 4 de horizonte), **desfasados entre empresas**: cada empresa arranca en una semana distinta (desfase de 0 a 15 semanas, ~5 empresas por desfase, repartido al azar con semilla fija). Las fotos de una misma empresa nunca comparten velas, ni de la imagen ni del horizonte.
- **Purga en los bordes:** cada foto va al bloque que contiene toda su ventana (12 + 4 semanas). Las que cruzan el borde entre dos bloques se descartan, así ningún período de tiempo se comparte entre bloques.
- **Imagen de 72×64 px**, dibujada píxel por píxel con numpy:
    - Fondo blanco.
    - Vela que sube: borde negro e interior blanco. Vela que baja: negra rellena.
    - Mecha de 1 px. Cada vela ocupa 6 px de ancho: 5 de cuerpo + 1 de separación.
    - Sin volumen: los 64 px de alto se usan para el precio, porque nos interesa solo dónde se ubican las velas. Sin ejes, fechas ni nombre de la empresa.
- **Escala:** el mínimo y el máximo salen solo de las 12 velas de la foto. Nada del horizonte entra a la imagen.
- **Píxeles:** se guardan en PNG con solo dos valores (0 = negro, 255 = blanco) y se pasan a 0–1 al cargarlos para entrenar (dividir por 255).

## Dataset generado

| Bloque | Rol | Fechas de corte distintas | Fotos | % de etiqueta 1 |
|---|---|---|---|---|
| cv1 2006–2009 | Cross validation | 193 | 929 | 17,3% |
| cv2 2010–2013 | Cross validation | 194 | 934 | 10,5% |
| cv3 2014–2017 | Cross validation | 194 | 934 | 9,5% |
| cv4 2018–2022 | Cross validation | 246 | 1.185 | 16,1% |
| test 2023–2026 | Test final | 185 | 889 | 16,4% |
| **Total** | | | **4.871** | |

Se purgaron 288 fotos (~6%) por cruzar un borde entre bloques. Con otro reparto de desfases (otra semilla), la proporción de 1 de cada bloque cambia como mucho 3,4 puntos.

Carpetas en Google Drive (dentro de "TP Final - Velas Japonesas"):

```
Datasets velas/
  12-4 blanco y negro/     ← notebooks/dataset_12velas_bn.ipynb (dataset principal)
  6-2 blanco y negro/      ← notebooks/dataset_6velas_bn.ipynb
  12-4 color/              ← notebooks/dataset_12velas_color.ipynb
     cada una con:
       imagenes.zip        (las fotos en imagenes/<bloque>/<0|1>/; el notebook del modelo lo descomprime en Colab)
       manifest.csv        (ticker, empresa, sector, fecha_corte, bloque, ret_4sem, etiqueta, archivo, huella)
       ejemplos.png
```

Cada notebook arma el dataset en el disco de Colab y lo publica en Drive solo si pasan todos los chequeos. Si ya había una versión, la renombra como respaldo ("ANTERIOR <fecha> - <nombre>").

Se genera con [notebooks/dataset_12velas_bn.ipynb](../notebooks/dataset_12velas_bn.ipynb).

## Evaluación

- **Cross validation (2006–2022):** 4 vueltas. En cada una, un bloque es validación y los otros 3 son train.
    - Sirve para elegir épocas y arquitectura, y para comparar el modelo A contra el B.
    - En algunas vueltas el modelo se entrena con años posteriores a los que valida, así que la CV no se usa para responder "¿gano plata?".
- **Test final (2023–2026):** se reentrena con todo 2006–2022 y se evalúa una sola vez. Es el resultado principal: entrenar con el pasado y predecir el futuro.
- **Métricas:**
    - AUC, con intervalo de confianza por bootstrap (remuestreando semanas, no fotos sueltas, porque las fotos de semanas cercanas están correlacionadas).
    - Precisión frente a la proporción de 1 **de cada bloque**.
    - Matriz de confusión.
    - Retorno promedio de las fotos elegidas por el modelo frente a comprar todas.
- **Desbalance:** las clases están entre 9,5% y 17% de etiquetas 1. La primera prueba se entrena sin pesos por clase (se pueden activar después para comparar). No se usa accuracy, porque decir siempre 0 acertaría entre el 83% y el 90% de las veces.
- **Decisión de "comprar":** probabilidad de 0,7 o más, fijada antes de correr. Con ese corte se informa cuántas fotos compraría el modelo y su precisión, contra la proporción de 1 del bloque. El AUC no depende del corte.
- **Épocas:** sin early stopping. Se entrena siempre 30 épocas, se mira la curva por época en la CV y el modelo final usa la época con mejor AUC medio de validación. La arquitectura y el entrenamiento están en [arquitectura.md](arquitectura.md).
- **A contra B:** 5 semillas por modelo, diferencia de AUC sobre las mismas fotos y test de McNemar sobre los casos donde no coinciden.

## Benchmark y controles

| Tipo | Referencia |
|---|---|
| Interno | Predecir siempre 0 · azar (AUC 0,5) · comprar siempre · regresión logística con datos simples de la foto (retorno y volatilidad de las 12 semanas, posición del último cierre dentro del rango) |
| Externo | Jiang, Kelly y Xiu (2023), *Journal of Finance* · réplica de BSIC (2026): AUC 0,517 con 20 acciones grandes de EE.UU. y partición temporal |
| Control de leakage | Entrenar con las etiquetas mezcladas al azar tiene que dar un AUC de ~0,5 |

**Expectativa:** un AUC entre 0,50 y 0,55. Si da 0,70 o más, primero se busca leakage.

## Limitaciones

- **Sesgo de supervivencia:** solo entran empresas que hoy siguen en el índice. Faltan las que quebraron o se hundieron (por ejemplo Lehman en 2008 o SVB en 2023), cuyas fotos serían 0. El dataset sobreestima los 1 y casi no muestra caídas que terminan mal. El efecto pesa más en 2006–2009 y en el sector financiero.
- **Umbral fijo de 8%:** las acciones volátiles tienen muchos más 1 que las tranquilas (de 1% en Southern Co. y Duke Energy a 27% en Apple y Freeport-McMoRan), y la foto normalizada no muestra esa diferencia.
- **Correlación con el mercado:** las fotos de semanas cercanas no son independientes, aunque sean de empresas distintas. Los desfases reparten los cortes en ~190 semanas por bloque, pero no eliminan esta correlación.
- **Validez externa:** los resultados valen para acciones grandes de EE.UU. entre 2006 y 2026.
