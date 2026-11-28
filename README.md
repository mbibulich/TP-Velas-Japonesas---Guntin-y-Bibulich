# TP Velas Japonesas — CNN sobre gráficos de velas

Trabajo final de Ciencia de Datos (Guntin y Bibulich). Una red convolutiva mira 12 velas semanales (~3 meses) de una acción del S&P 500 y estima si en las 4 semanas siguientes subirá **un 8% o más**.

- Diseño vigente: [docs/diseno.md](docs/diseno.md)
- Cómo llegamos a ese diseño: [docs/bitacora.md](docs/bitacora.md)
- Qué entra y qué sale del modelo, y control de leakage: [docs/flujo_datos.md](docs/flujo_datos.md)
- Para generar el dataset: [notebooks/01_dataset_yfinance.ipynb](notebooks/01_dataset_yfinance.ipynb)

## Estructura

```
TP-Velas-Japonesas/
├── README.md
├── requirements.txt
├── config.yaml                      # parámetros (velas, umbral, bloques, empresas)
├── .gitignore
├── docs/
│   ├── diseno.md                    # pregunta, dataset, evaluación, benchmark, limitaciones
│   ├── bitacora.md                  # log de decisiones para el informe
│   ├── flujo_datos.md               # entrada/salida del modelo y control de leakage
│   └── img/ejemplos_fotos.png       # grilla de fotos de ejemplo
├── src/                             # código reutilizable (.py) que importan los notebooks
├── notebooks/                       # notebooks que se corren en Colab
│   └── 01_dataset_yfinance.ipynb    # selección de empresas, datos, fotos y chequeos
└── dataset/                         # NO va a GitHub: vive en Google Drive (ver abajo)
```

Las carpetas `src/` y `notebooks/` se van completando a medida que avanza el trabajo (modelo A, modelo B, evaluación y benchmark).

## Cómo trabajamos: GitHub + Colab

| Qué | Dónde |
|---|---|
| Código (`src/`, `notebooks/`), `config.yaml` y documentación | GitHub |
| Datos, imágenes, manifest y modelos entrenados | Google Drive (carpeta del TP) |
| Ejecución (descarga, imágenes, entrenamiento) | Colab, con GPU |
| Edición de markdown y de código liviano | La compu de cada uno o la web de GitHub |

**Por qué así:** GitHub ordena el código y guarda el historial de cambios. Las imágenes y los modelos pesan demasiado para GitHub, y el cómputo lo pone Colab.

### Abrir un notebook en Colab

En Colab: *Archivo → Abrir cuaderno → GitHub*, y pegar la URL del repo. El notebook del dataset monta Google Drive y guarda ahí las fotos. La ruta se ajusta en la variable `BASE`, en la primera celda.

### Cómo guardar cambios

- **Notebooks:** en Colab, *Archivo → Guardar una copia en GitHub*.
- **Archivos `.py` y markdown:** editarlos en la compu y hacer `git push`, o editarlos directo en la web de GitHub.
- Trabajar en ramas por persona o por tarea, y unirlas a `main` con pull requests. Así queda registrado quién cambió qué, lo cual también sirve para mostrar el proceso.

## Reproducibilidad

- Los parámetros están en `config.yaml` y en la celda de parámetros del notebook; el resto del código no tiene números sueltos.
- Semillas fijas para la selección de ejemplos, el entrenamiento y el bootstrap.
- El manifest guarda, para cada foto, su empresa, su fecha de corte y su bloque, así cualquier resultado se puede rastrear hasta la foto que lo generó.
