# TP Velas Japonesas — CNN sobre gráficos de velas

Trabajo final de Ciencia de Datos (Guntin y Bibulich). Una red convolutiva mira 12 velas semanales (~3 meses) de una acción del S&P 500 y estima si en las 4 semanas siguientes subirá **un 8% o más**.

- Para generar el dataset: [notebooks/dataset_12velas_bn.ipynb](notebooks/dataset_12velas_bn.ipynb)
- Modelo 1 (CNN propia en los tres datasets): [notebooks/modelo_1_cnn_12velas_bn.ipynb](notebooks/modelo_1_cnn_12velas_bn.ipynb)
- Resultados del modelo 1: [resultados/modelo_1/](resultados/modelo_1/)
- Diseño vigente: [docs/diseno.md](docs/diseno.md)
- Cómo llegamos a ese diseño: [docs/bitacora.md](docs/bitacora.md)
- Resumen de las decisiones: [docs/resumen_decisiones.md](docs/resumen_decisiones.md)
- Qué entra y qué sale del modelo, y control de leakage: [docs/flujo_datos.md](docs/flujo_datos.md)
- La red, de la versión acordada a la final: [docs/arquitectura.md](docs/arquitectura.md)

## Estructura

```
TP-Velas-Japonesas/
├── README.md
├── requirements.txt
├── config.yaml                 # resumen de los parámetros (período, ventana, horizonte, empresas, modelo 1)
├── docs/
│   ├── diseno.md               # pregunta, definiciones, dataset, evaluación, benchmark
│   ├── bitacora.md             # log de decisiones para el informe
│   ├── resumen_decisiones.md   # las decisiones en una página
│   ├── flujo_datos.md          # entrada/salida del modelo y control de leakage
│   ├── arquitectura.md         # la CNN: versión inicial, final y por qué cambió
│   └── img/                    # figuras de los docs
├── notebooks/                  # cada notebook tiene todo su código adentro (se corren en Colab)
│   ├── dataset_12velas_bn.ipynb         # fotos de 12 velas en blanco y negro (principal)
│   ├── dataset_12velas_color.ipynb      # las mismas fotos, en color
│   ├── dataset_6velas_4sem_bn.ipynb     # fotos de 6 velas en blanco y negro, horizonte de 4 semanas (mismos cortes que 12 velas)
│   └── modelo_1_cnn_12velas_bn.ipynb    # modelo 1: CNN propia 3×3 en los tres datasets, CV y test
├── resultados/                 # copia de lo que generan los notebooks (en Drive: resultados/ y Datasets velas/)
│   ├── modelo_1/               # curvas, matrices de confusión, Grad-CAM y tablas de AUC y pérdida
│   └── datasets/               # grilla de ejemplos de cada dataset
└── data/                       # NO va a GitHub: vive en Google Drive (ver abajo)
```

Los notebooks se guardan con las salidas de su última corrida, así se pueden leer en GitHub sin correrlos.

## Resultados del modelo 1

Corrida del 01/12 (`modelo_1_cnn_12velas_bn_v5` en Drive): filtros 8/16/32, kernel 3×3, dropout 0,5, densa de 16, pesos por clase, 30 épocas, 3 semillas y corte 0,5. AUC promedio de las 3 semillas.

| Dataset | AUC validación (promedio cv1–cv4) | Mejor época | AUC test 2023–2026 |
|---|---|---|---|
| 12 velas b/n | 0,576 | 1 | 0,516 |
| 12 velas color | 0,579 | 3 | 0,518 |
| 6 velas b/n | 0,554 | 1 | 0,509 |

En [resultados/modelo_1/](resultados/modelo_1/), para cada dataset (`12velas_bn`, `12velas_color`, `6velas_bn`):

| Archivo | Qué es |
|---|---|
| `curvas_<dataset>.png` / `.csv` | Pérdida y AUC de train y validación por época, para cada bloque y semilla |
| `resultados_auc.csv` | AUC de validación por bloque, promedio, mejor época y minutos de entrenamiento |
| `resultados_perdida.csv` | Pérdida de train y validación en la mejor época y en la última |
| `matriz_cv_<dataset>.png` | Matriz de confusión en validación (cv1–cv4 juntos) |
| `matriz_test_<dataset>.png` | Matriz de confusión en test 2023–2026 |
| `gradcam_aciertos_<dataset>.png` / `gradcam_errores_<dataset>.png` | Grad-CAM: qué parte de la foto empuja hacia "sube" (rojo) o "no sube" (azul) |

## Cómo trabajamos: GitHub + Drive + Colab

| Qué | Dónde |
|---|---|
| Código | GitHub, con copia de los notebooks en Drive (`Codigos/`), que es la que se corre |
| Documentación (`docs/`) | GitHub |
| Resultados (figuras y tablas) | Drive (`resultados/`), con copia en GitHub (`resultados/`) |
| Dataset (datos crudos, imágenes, manifest) | Google Drive (carpeta del TP) |
| Bibliografía (textos/PDFs y resúmenes), informe, presentación, Colabs y transcripts | Google Drive (carpeta del TP) |
| Ejecución (descarga, imágenes, entrenamiento) | Colab, con GPU |

**Por qué así:** GitHub ordena el código y guarda el historial de cambios. Las imágenes del dataset pesan demasiado para GitHub, y el cómputo lo pone Colab.

### De dónde lee el código Colab

Los Colabs **no usan GitHub**: leen todo de la carpeta del TP en Drive.

| Qué | Dónde está en Drive |
|---|---|
| Notebooks del modelo | `Codigos/Collab - Modelos/` (la versión final es `modelo_1_cnn_12velas_bn_v5.ipynb`) |
| Notebooks de los datasets | `Codigos/Collab-Datasets/` |
| Datasets | `Datasets velas/` |
| Resultados | `resultados/modelo1_pesos/` (los de la versión final) |

Cada notebook tiene todo su código adentro. GitHub guarda una copia y el historial.

### Dataset (solo en Drive)

Cada dataset está en `Datasets velas/<nombre>/` con `imagenes.zip` (4.871 fotos PNG ordenadas por bloque y etiqueta, de 1,8 a 2,9 MB), `manifest.csv` (una fila por foto: ticker, empresa, sector, fecha de corte, bloque, retorno, etiqueta, archivo y huella) y `ejemplos.png`. Los nombres de carpeta son `12-4 blanco y negro`, `12-4 color` y `6-4 blanco y negro`. Para regenerarlos, correr los notebooks `dataset_*.ipynb`.

### Cómo guardar cambios

- **Notebooks:** en Colab, *Archivo → Guardar una copia en GitHub*.
- **Markdown y `config.yaml`:** editarlos en la compu y hacer `git push`, o editarlos directo en la web de GitHub.
- **Resultados:** copiar a `resultados/` los archivos nuevos de Drive, con nombres sin espacios.
- Trabajar en ramas por persona o por tarea, y unirlas a `main` con pull requests. Así queda registrado quién cambió qué, lo cual también sirve para mostrar el proceso.

## Reproducibilidad

- Los parámetros están al principio de cada notebook; `config.yaml` los resume. Si se cambian, cambiarlos en los dos lados.
- Semillas fijas para los desfases de los cortes y para el entrenamiento.
- El manifest guarda, para cada foto, su fecha de corte y su bloque, así cualquier resultado se puede rastrear hasta la foto que lo generó.
