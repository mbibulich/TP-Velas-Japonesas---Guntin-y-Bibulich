# Resumen de decisiones — TP Velas Japonesas

Las decisiones en una página, en orden, con lo que cambió en el camino. El detalle está en la [bitácora](bitacora.md).

## 1. Punto de partida

- **Consigna del profe:** clasificación binaria de imágenes de velas, etiqueta con un criterio financiero objetivo, píxeles de 0 a 1, comparar una foto larga contra una foto larga más una corta, y "no se compliquen".
- **Primera idea del equipo, descartada:** que la red encontrara patrones de velas sola y los comparara con los 16 de los manuales, o que aprendiera esos 16 patrones por sector. Eran varias investigaciones en una, y reconocer un patrón no dice qué pasa después con el precio.

## 2. Tipo de pregunta

- **Elegida:** "¿supera una suba de X% en un horizonte?". Se traduce directo en comprar o no comprar.
- **Descartadas:** ganancia frente a riesgo (mal definida), dirección del precio (la más estudiada, poca señal), volatilidad (no dice si sube o baja) y "toca +3% antes que −1,5%" (necesita datos dentro del día).
- **Binaria y no multiclase:** la primera versión tenía tres clases (sube, estable, baja). Pasamos a binaria: una sola pregunta y menos clases desbalanceadas.

## 3. Universo de empresas

- **Semiconductores → software → S&P 500.** Los dos sectores tenían pocas empresas con historia, que se mueven juntas.
- **S&P 500:** lo primero que compraría un inversor sin conocimientos de finanzas; empresas líquidas, elegidas por un comité con reglas públicas.
- **De 75 a 77 empresas:** la idea inicial eran 15 por sector en 5 sectores armados por nosotras. Después usamos los 11 sectores GICS del S&P 500, con 7 por sector.
- **Selección:** las 7 de cada sector con más volumen negociado en dólares en 2005, el año anterior al período. Elegir las más grandes de hoy habría metido a las ganadoras (Nvidia, Tesla).
- **Una sola clase de acción por empresa:** GOOG y GOOGL daban 26 fotos idénticas.

## 4. La pregunta final

> ¿Puede una CNN que ve 12 velas semanales (~3 meses) anticipar si la acción sube 8% o más en las 4 semanas siguientes, acertando más que eligiendo al azar?

- **De 60 velas diarias a 12 semanales:** misma mirada de 3 meses, sin el ruido diario. Lo sugirió el profe.
- **De "+1 desvío de la acción" a 8% fijo:** el umbral relativo igualaba las empresas, pero era difícil de explicar y verificar. El 8% es simple; la diferencia de volatilidad queda como limitación. También evaluamos medir la suba frente al S&P 500, pero complejizaba la pregunta.
- **Estable o baja = 0:** no comprar también es una decisión útil.

## 5. Las imágenes

- **72×64 px**, dibujadas píxel por píxel con numpy: 12 velas × 6 px de ancho, 64 de alto (aproximadamente como Jiang et al.).
- **No 180×180:** ese tamaño es para fotos reales; acá solo sumaría píxeles sin información.
- **Blanco y negro:** si la vela sube o baja ya se ve en la forma. Lo pusimos a prueba con un dataset en color: dio lo mismo.
- **Sin volumen:** la primera versión lo tenía abajo; lo sacamos para estudiar solo las velas.

## 6. Leakage

- **Escala de la foto = mínimo y máximo de sus propias 12 velas.** Nada del futuro entra en la imagen, y el techo de la foto no anticipa nada: el precio lo supera el 43% de las veces.
- **Un corte cada 16 semanas (12 + 4) por empresa.** Al principio las 77 empresas cortaban en las mismas fechas; después los desfasamos por empresa y purgamos las fotos que cruzan un borde entre bloques.
- **Partición por tiempo, nunca al azar:** las acciones de una misma semana van en la misma dirección el 71% de las veces.
- **Chequeos automáticos en los notebooks del dataset:** nada posterior al corte, sin fotos repetidas ni superpuestas, cada fecha en un solo bloque.

## 7. Partición y evaluación

- **Cross validation con 4 bloques** (2006–09, 2010–13, 2014–17, 2018–22) para decidir épocas y comparar cambios, y **test 2023–2026 usado una sola vez**.
- **El dataset arranca en 2006:** 2005 solo se usa para elegir las empresas.
- **Métricas:** AUC, matriz de confusión y precisión contra la proporción de 1 de cada bloque. No accuracy.

## 8. Arquitectura: de la acordada a la final

| | Acordada | Final |
|---|---|---|
| Filtros | 32 / 64 / 128 | 8 / 16 / 32 |
| Densa | 64 | 16 |
| Dropout | 0,3 | 0,5 |
| Pesos por clase | No | Sí |
| Corte para decir "sube" | 0,7 | 0,5 |
| Semillas | 5 | 3 |

Lo demás no cambió: 3 bloques de Conv 3×3 + ReLU + MaxPool 2×2 (2 en 6 velas), Flatten, Adam 0,001, batch 64, 30 épocas sin early stopping. La VGG16 preentrenada dio menos (0,537). Detalle en [arquitectura.md](arquitectura.md).

## 9. Datasets para poner a prueba decisiones

- **Color:** mismas fotos y etiquetas que b/n. No aporta (0,579 contra 0,576).
- **6 velas que predice 4:** mismas fotos y etiquetas. Ver 3 meses ayuda un poco (0,576 contra 0,554).
- **6 velas que predecía 2 semanas, descartado:** cambiaba la pregunta, no solo la ventana. Fue nuestro error.

## 10. Resultado

- **Validación:** AUC 0,576 en 12 velas b/n; **test:** 0,516, prácticamente el azar, igual que la réplica de BSIC (0,517).
- Ningún cambio movió el AUC de validación fuera de 0,567–0,580, y los tiempos tampoco cambian (4 a 5 minutos por dataset).
- La red aprende todo en la primera época y después memoriza.

## 11. Limitaciones declaradas

- **Sesgo de supervivencia:** faltan las empresas que quebraron (Lehman, SVB).
- **El umbral fijo favorece a las acciones volátiles.**
- **Correlación con el mercado:** las fotos de semanas cercanas no son independientes.
- **Test en un solo contexto:** 2023–2026 fue alcista.

## 12. Herramientas y organización

- **yfinance en Colab:** `GOOGLEFINANCE` no deja leer datos históricos por código.
- **Carpetas `bloque/0` y `bloque/1`:** el formato de Keras visto en clase. Cada vuelta de la CV junta carpetas sin copiar fotos.
- **GitHub para código, documentación y resultados; Drive para el dataset; Colab para ejecutar.**
