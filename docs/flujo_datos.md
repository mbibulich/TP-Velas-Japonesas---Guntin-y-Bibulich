# Flujo de datos y control de leakage

Qué entra al modelo, qué lee y qué esperamos que salga, y por qué ningún dato del futuro llega a la entrada.

**Regla central:** todo lo que ve el modelo termina en la semana de corte *t*. Lo posterior a *t* se usa solo para corregir, es decir, para la etiqueta.

## 1. Una muestra en el tiempo

```
        FOTO (lo que ve el modelo)                       HORIZONTE (solo para corregir)
 ├────────── 12 velas semanales ──────────┤├──── 4 velas semanales ────┤
 t-11                                     t  t+1                     t+4

 Escala de la imagen = mín y máx de las 12 velas de la foto    → solo pasado
 Etiqueta            = 1 si Close(t+4) / Close(t) − 1 ≥ 8%     → usa el futuro, pero NO entra al modelo
 Próximo corte: t + 16 → la foto siguiente empieza en t+5 (no comparte ninguna vela)
```

## 2. De los datos crudos a la predicción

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

## 3. Entrada, lectura y salida del modelo

| | |
|---|---|
| **Entrada** | 1 imagen de 72×64 px, 1 canal, valores de 0 a 1 |
| **Qué lee** | La forma y la ubicación de 12 velas semanales, hasta *t* |
| **Qué NO lee** | Volumen, empresa, sector, fecha, precio en dólares, nada posterior a *t* |
| **Salida** | Probabilidad de que la acción suba 8% o más en las 4 semanas siguientes |
| **Decisión** | "Comprar" si la probabilidad supera un corte elegido en la cross validation |
| **Se compara contra** | La etiqueta real (0/1) |

## 4. Partición en el tiempo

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

- Cada empresa arranca en una semana distinta (desfase de 0 a 15 semanas), así cada bloque tiene ~190 semanas de corte distintas en vez de 12 a 16.
- Cada foto va al bloque que contiene toda su ventana (12 + 4 semanas). Las que cruzan el borde entre dos bloques se descartan (purga), así ningún período se comparte entre bloques.

## 5. Dónde podría haber leakage y cómo lo evitamos

| Riesgo | Cómo pasaría | Control en el diseño | Chequeo automático en el notebook |
|---|---|---|---|
| Escala con datos futuros | Normalizar con el mín/máx de una serie más larga o que incluya el horizonte | Mín/máx solo de las 12 velas de la foto | `assert` de que la foto termina en el corte y el horizonte empieza después |
| Fotos que comparten velas | Cortes demasiado seguidos | Cortes cada 16 semanas | `assert` de que la foto siguiente de cada empresa empieza después del horizonte de la anterior |
| Fotos repetidas | Dos clases de acción de la misma empresa (GOOG/GOOGL) | Una sola clase por empresa | `assert` sin duplicados de empresa y fecha, y sin imágenes idénticas (huella) |
| Factor mercado (la misma semana en train y test) | Repartir fotos al azar, o fotos que cruzan el borde entre bloques | Bloques por fecha + purga de las fotos que cruzan un borde | `assert` de que cada fecha está en un solo bloque y de que ningún bloque comparte semanas con el siguiente |
| Elegir empresas con información del período | Ranking de capitalización de hoy | Volumen de 2005 | El código de selección solo baja datos de 2005 |
| Ajustar el modelo mirando el test | Probar variantes contra el test | Las variantes se comparan solo en la CV; el test se corre una vez | Registro en la bitácora |

## 6. ¿El techo y el piso de la foto le enseñan algo falso al modelo?

No. Con 2.178 fotos reales, el precio supera el techo de la foto el **43%** de las veces en el mes siguiente. La proporción de subas fuertes fue la misma esté donde esté el último cierre (~20% abajo, en el medio o arriba). El techo es el máximo del pasado, el mismo que ve cualquiera que mira el gráfico. Ver la etapa 13 de la bitácora.

## 7. Señales de alarma al ver resultados

- **AUC de 0,70 o más:** muy por encima del benchmark (0,50–0,55). Primero se busca leakage.
- **Entrenar con etiquetas mezcladas al azar da un AUC claramente mayor a 0,5:** hay una filtración en el proceso.
- **Mucha diferencia entre la CV y el test final:** posible ajuste de más en desarrollo, o diferencias de mercado entre períodos (la proporción de 1 va de 10% a 19% según el bloque).
