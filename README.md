# TP Velas Japonesas — CNN sobre gráficos de velas

Trabajo final de Ciencia de Datos (Guntin y Bibulich). Una red convolutiva mira 12 velas semanales (~3 meses) de una acción del S&P 500 y estima si en las 4 semanas siguientes subirá **un 8% o más**.

- Para generar el dataset: [notebooks/dataset_12velas_bn.ipynb](notebooks/dataset_12velas_bn.ipynb)
- Diseño vigente: [docs/diseno.md](docs/diseno.md)
- Cómo llegamos a ese diseño: [docs/bitacora.md](docs/bitacora.md)
- Qué entra y qué sale del modelo, y control de leakage: [docs/flujo_datos.md](docs/flujo_datos.md)
- Qué arquitectura comparamos y cómo decidimos: [docs/arquitectura.md](docs/arquitectura.md)

## Estructura

```
TP-Velas-Japonesas/
├── README.md
├── requirements.txt
├── config.yaml                 # todos los parámetros (período, ventana, horizonte, empresas…)
├── docs/
│   ├── diseno.md               # pregunta, definiciones, dataset, evaluación, benchmark
│   ├── bitacora.md             # log de decisiones para el informe
│   ├── flujo_datos.md          # entrada/salida del modelo y control de leakage
│   ├── arquitectura.md         # qué CNN comparamos y regla de decisión
│   └── img/                    # figuras de los docs
├── src/                        # código reutilizable (.py), lo importan los notebooks
│   ├── seleccion.py            # elige las empresas (7 por sector, volumen 2005)
│   ├── datos.py                # descarga OHLCV con yfinance
│   ├── etiquetas.py            # cortes de las fotos y etiqueta
│   ├── imagenes.py             # dibuja foto larga y corta (solo con las velas de la foto)
│   ├── modelos.py              # CNN A y CNN B (Keras Functional)
│   └── evaluacion.py           # CV por bloques, test final, métricas, benchmark
├── notebooks/                  # notebooks cortos que llaman a src/ (se corren en Colab)
│   ├── dataset_12velas_bn.ipynb         # fotos de 12 velas en blanco y negro (principal)
│   ├── dataset_12velas_color.ipynb      # las mismas fotos, en color
│   ├── dataset_6velas_bn.ipynb          # fotos de 6 velas en blanco y negro, horizonte de 2 semanas
│   └── modelo_1_cnn_12velas_bn.ipynb    # modelo 1: CNN propia 3×3 en 12 velas b/n
└── data/                       # NO va a GitHub: vive en Google Drive (ver abajo)
```

Los archivos de `src/` y `notebooks/` se van completando a medida que avanza el trabajo.

## Cómo trabajamos: GitHub + Drive + Colab

| Qué | Dónde |
|---|---|
| Código (`src/`, `notebooks/`), `config.yaml` y documentación (`docs/`) | GitHub |
| Dataset (datos crudos, imágenes, manifest) y modelos entrenados | Google Drive (carpeta del TP) |
| Bibliografía (textos/PDFs y resúmenes), informe, Colabs y transcripts | Google Drive (carpeta del TP) |
| Ejecución (descarga, imágenes, entrenamiento) | Colab, con GPU |

**Por qué así:** GitHub ordena el código y guarda el historial de cambios. Las imágenes y los modelos pesan demasiado para GitHub, y el cómputo lo pone Colab.

### Primera celda de cada notebook en Colab

```python
from google.colab import drive
drive.mount('/content/drive')

!git clone https://github.com/mbibulich/TP-Velas-Japonesas---Guntin-y-Bibulich.git tp-velas
%cd tp-velas
!pip install -q -r requirements.txt

import glob  # la carpeta del TP no está en la raíz de MyDrive: se busca
DATA_DIR = glob.glob('/content/drive/MyDrive/**/TP Final - Velas Japonesas/Datasets velas', recursive=True)[0]
```

Si el repo es privado, Colab necesita un token de GitHub para clonarlo. Otra opción es hacer el repo público.

### Cómo guardar cambios

- **Notebooks:** en Colab, *Archivo → Guardar una copia en GitHub*.
- **Archivos `.py` y markdown:** editarlos en la compu y hacer `git push`, o editarlos directo en la web de GitHub.
- Trabajar en ramas por persona o por tarea, y unirlas a `main` con pull requests. Así queda registrado quién cambió qué, lo cual también sirve para mostrar el proceso.

## Reproducibilidad

- Todos los parámetros están en `config.yaml`; los notebooks no tienen números sueltos.
- Semillas fijas para la selección, el entrenamiento y el bootstrap.
- El manifest guarda, para cada foto, su fecha de corte y su bloque, así cualquier resultado se puede rastrear hasta la foto que lo generó.
