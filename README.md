# ENAHO Perú

[Español](#español) · [English](#english) · [Yarpuy](https://github.com/paulcorcuera/Yarpuy) · [MIT](LICENSE)

## Español

Este repositorio prepara microdatos de la **Encuesta Nacional de Hogares (ENAHO)** del Instituto Nacional de Estadística e Informática (INEI) del Perú. Permite estudiar a los hogares y a sus miembros en **19 cortes anuales de 2007 a 2025**, seguir a una misma persona entre dos entrevistas en **18 pares de años consecutivos** y preparar por separado el módulo de vivienda de los **cuatro trimestres de 2025**.

Elige Python para obtener CSV en UTF-8 o Stata para obtener DTA. Ambos programas parten de los mismos originales y hacen los cálculos por separado. Para usar una base basta una de las dos rutas. La comparación entre rutas es opcional.

### Clonar y empezar con 2025

Instala Git y ejecuta en una terminal los siguientes comandos. Si también vas a replicar [Yarpuy](https://github.com/paulcorcuera/Yarpuy), clona ambos repositorios en la misma carpeta de trabajo para que queden uno al lado del otro.

~~~sh
git clone https://github.com/paulcorcuera/ENAHO-Peru.git
cd ENAHO-Peru
~~~

Ejecuta los programas desde la carpeta que contiene [master.py](master.py) y [master.do](master.do). El clon incluye código e inventarios. La primera ejecución descarga del INEI los archivos que necesita. Reserva espacio para los ZIP, los DTA extraídos, los temporales y las bases de salida. Como referencia, las 79 bases de salida juntas ocuparon unos 2,16 GB en Python o 0,99 GB en Stata, sin contar los originales.

**Con Python 3.11 o 3.12**, crea un entorno virtual y actívalo. En macOS o Linux puedes usar `python3` para el primer comando si así se llama tu intérprete.

~~~sh
python -m venv .venv
~~~

En PowerShell ejecuta `.\.venv\Scripts\Activate.ps1`. En Bash o Zsh usa `source .venv/bin/activate`. Instala NumPy y pandas con las versiones de [requirements.txt](requirements.txt) y procesa un año.

~~~sh
python -m pip install -r requirements.txt
python master.py 2025 2025
~~~

**Con Stata 17 o posterior**, abre una sesión nueva, usa `cd` para situarte en la raíz de ENAHO-Peru y ejecuta en la ventana de comandos de Stata lo siguiente. El programa limpia la memoria al empezar.

~~~stata
do master.do 2025 2025
~~~

La descarga desde Stata requiere Java. En Windows de 64 bits, [fetch.do](code/download/fetch.do) instala en `.tools/` una copia portátil de Python 3.12.10 tras verificar su SHA-256. En otros sistemas busca `python3`. Para elegir tu propio Python 3.11 o 3.12, define `YARPUY_PYTHON` con la ruta al ejecutable antes de iniciar Stata. El auxiliar solo descarga, verifica y extrae archivos. Stata hace todas las uniones y los cálculos. Con los DTA extraídos, el modo local funciona sin Python ni conexión.

**Comprueba el resultado.** Busca `hogares_2025`, `survey_2025` y `personas_2025` en `output/python/` con extensión `.csv` o en `output/stata/` con extensión `.dta`. En la edición de referencia tienen 33 702, 115 145 y 83 345 filas, respectivamente. Son conteos de registros de la muestra.

### Elegir el período y el producto

Los dos años incluyen los extremos del intervalo. Repite el año para un único corte. Si omites ambos años se procesa todo el período 2007–2025. El modo predeterminado `all` prepara los cortes y los pares consecutivos. La vivienda trimestral se solicita aparte. Usa una columna de la tabla y elige el ejemplo que necesites.

| Objetivo | Terminal con Python | Sesión de Stata |
|---|---|---|
| Solo cortes anuales | `python master.py 2024 2025 --target annual` | `do master.do 2024 2025 fetch annual` |
| Dos cortes y su panel | `python master.py 2024 2025` | `do master.do 2024 2025` |
| Solo panel, con los cortes ya preparados | `python master.py 2024 2025 --target panel` | `do master.do 2024 2025 fetch panel` |
| Todos los cortes y paneles | `python master.py 2007 2025` | `do master.do 2007 2025` |
| Vivienda por trimestre de 2025 | `python master.py 2025 2025 --target quarterly` | `do master.do 2025 2025 fetch quarterly` |

Para `panel` necesitas al menos dos años consecutivos y los archivos `personas` de ambos años generados con el mismo lenguaje. El par 2024–2025 usa la edición longitudinal 2021–2025. El procesamiento trimestral conserva la no respuesta y deja las rutinas del INEI en `data/raw/trimestral/2025/rutinas/` para el cálculo del ingreso mínimo referencial (IMR) en Yarpuy.

### Obtener y reutilizar los originales

Consulta [Microdatos del INEI](https://proyectos.inei.gob.pe/microdatos/) o el [catálogo de encuestas](https://proyectos.inei.gob.pe/iinei/srienaho/Consulta_encuesta2.asp). Los inventarios especifican la URL de cada archivo y las rutas `path` y `extract` relativas a `data/raw/`.

| Inventario | Archivos que se utilizan |
|---|---|
| [sources.csv](spec/sources.csv) | Módulos anuales 02 (miembros), 03 (educación), 04 (salud), 05 (empleo e ingresos) y 34 (Sumaria). [variables.txt](spec/variables.txt) enumera los campos comunes. Los programas ajustan la lectura según el año. |
| [panels.csv](spec/panels.csv) | Ediciones de panel identificadas por su último año. [links.csv](spec/links.csv) indica qué edición, indicador de enlace y factor de expansión corresponden a cada par. |
| [imr.csv](spec/imr.csv) | Módulo 01 de vivienda, por trimestre de 2023 a 2025, y rutinas de pobreza de 2025. El procesamiento `quarterly` cubre solo 2025. |

Si prefieres **descargar primero y procesar después**, estos comandos obtienen los originales de los dos cortes y del panel 2024–2025. La última línea procesa los tres sin conexión.

~~~sh
python code/download/fetch.py 2024 2025 spec/sources.csv
python code/download/fetch.py 2025 2025 spec/panels.csv
python master.py 2024 2025 --local
~~~

~~~stata
do code/download/fetch.do 2024 2025 spec/sources.csv
do code/download/fetch.do 2025 2025 spec/panels.csv
do master.do 2024 2025 local
~~~

Para descargar todo el inventario auxiliar del IMR, usa `python code/download/fetch.py 2023 2025 spec/imr.csv` o `do code/download/fetch.do 2023 2025 spec/imr.csv`. Puedes combinar `--local` con `--target annual`, `--target panel` o `--target quarterly`. En Stata reemplaza `fetch` por `local` en la tabla anterior.

- **Si ya tienes los ZIP**, colócalos en `data/raw/archives/` con los nombres indicados en `path` y ejecuta el modo de descarga. El [descargador](code/download/fetch.py) reutiliza y extrae los archivos. Guarda la URL y el SHA-256 en un archivo `.source.json` junto a cada ZIP. Solo las filas con `sha256` en el inventario fijan una versión comprobada de antemano.
- **Si ya tienes los DTA**, usa el modo local. Por defecto se buscan en `data/raw/2025/`, `data/raw/panel/2021-2025/` o `data/raw/trimestral/2025/t1/` a `t4/`, según el producto. Para otra ubicación define `ENAHO_RAW` con la carpeta que contiene `2025/` o `raw_2025/` y `ENAHO_PANEL` con la que contiene `2021-2025/` o `PANEL 2021-2025/`. Define las variables antes de abrir la sesión. Los trimestres se buscan dentro de `ENAHO_RAW/trimestral/2025/`.
- **Si falla una descarga**, revisa la URL del inventario y, en Stata, `.tools/download.log`. Puedes guardar manualmente el ZIP original de la misma edición en la ruta prevista y volver a ejecutar la descarga. Ante una diferencia de SHA-256, verifica la edición, la fecha y las variables antes de sustituir archivos. Si se detectan varias copias de un DTA en subcarpetas, conserva una única revisión en la ruta de lectura.

### Entender las bases y las variables

| Ejemplo de archivo | Unidad de observación y contenido |
|---|---|
| `hogares_2025` | Un hogar de la Sumaria. Incluye pobreza, ingresos del hogar, líneas de pobreza, factor y presencia de menores de seis años. |
| `survey_2025` | Un miembro del padrón completo. Incorpora educación, salud, empleo y Sumaria. Los campos `merge_*` valen 3 si hubo coincidencia y 1 si solo aparece en el padrón. |
| `personas_2025` | Un residente de 14 a 120 años con factor laboral válido. Incluye actividad, categoría laboral, formalidad, ingresos, horas, educación y diseño de la muestra. |
| `panel_2024_2025` | Una persona observada en ambos años, con variables de origen `_o` y destino `_d`, diseño de origen y factor longitudinal `peso`. |
| `hogares_2025_T1` a `hogares_2025_T4` | Un hogar por trimestre, con mes, geografía, resultado de entrevista (`result`) y factor trimestral (`factor`). |

**Claves.** Cada hogar se identifica por `conglome vivienda hogar` dentro de su archivo. Añade `codperso` para identificar a la persona. Lee estas claves anuales y `ubigeo` como texto para preservar ceros iniciales. Las claves del panel son numéricas porque cambia el ancho de los códigos. Para cruzarlo con los cortes, convierte las cuatro claves anuales a enteros y usa las del año correspondiente. Una persona puede cambiar de clave.

**Interpretación.**

- `anio` y `mes` indican la entrevista. `mes_ref` es el mes anterior en la escala de Stata, con enero de 1960 igual a 0. `ingreso` mide el ingreso mensual de la ocupación principal en soles corrientes. Yarpuy aplica el índice de precios al consumidor (IPC) y hace las comparaciones con la remuneración mínima vital (RMV).
- En `personas`, `peso` es `fac500a`. `he_estrato` agrupa dominio y estrato, y `he_upm` identifica conglomerados dentro del estrato. `area` vale 0 en zonas urbanas y 1 en rurales. Para sexo, nivel educativo y estrato se prioriza el módulo de empleo.
- `status` distingue ocupado (1), desocupado (2) e inactivo (3) según las respuestas al cuestionario. `ocu500` conserva el código del INEI. `estado` distingue asalariado formal (1), asalariado informal (2), independiente (3), familiar sin pago (4), desocupado (5) e inactivo (6). Los casos sin clasificar quedan vacíos.
- En 2024 y 2025 los programas reconstruyen `ocupinf` y `emplpsec` con datos de empleo y salud sobre actividad, registro de la unidad, tamaño, categoría laboral y seguro financiado por el empleador. `pobre` vale 1 para los códigos 1 y 2 de `pobreza` de la Sumaria.
- El panel exige claves completas, coincidencia de sexo, un aumento de edad de cero a dos años y factor longitudinal positivo. `peso_o` y `peso_d` son factores transversales. Para los pares que empiezan en 2020, 2021 o 2022 se cruzan las ocho claves de la edición 2020–2024 con los factores de la edición 2019–2023.

### Verificar los resultados y continuar en Yarpuy

Si ejecutaste ambas rutas con los mismos originales, compara los cortes y el panel con la primera línea. Usa la segunda después de preparar los trimestres en ambos lenguajes.

~~~sh
python tests/compare.py 2024 2025
python tests/compare.py 2025 2025 --target quarterly
~~~

La [prueba](tests/compare.py) compara columnas, filas, claves, cadenas y valores faltantes. Para los números usa tolerancia absoluta de `1e-9` y relativa de `1e-11`. Cada archivo verificado termina en `OK`. El panel 2024–2025 de referencia contiene 20 343 personas.

La [guía de replicación de Yarpuy](https://github.com/paulcorcuera/Yarpuy/blob/main/replication/README.md) usa `personas_2025` para calcular la proporción de trabajadores informales entre los ocupados en pobreza y la proporción de personas en pobreza entre los ocupados informales.

### Licencia y fuente

El código original se distribuye bajo la [licencia MIT](LICENSE). Los microdatos y las rutinas del INEI conservan las condiciones de su fuente. Mantén los originales y los resultados individuales fuera de Git. Al publicar análisis, identifica al INEI, la ENAHO, los años y módulos utilizados, y la revisión del código que ejecutaste.

---

## English

[Volver al español](#español) · [Yarpuy](https://github.com/paulcorcuera/Yarpuy#english)

This repository prepares microdata from Peru’s **National Household Survey (Encuesta Nacional de Hogares, ENAHO)**, produced by the National Institute of Statistics and Informatics (INEI). You can study households and their members in **19 annual cross-sections from 2007 to 2025**, follow individuals across interviews in **18 consecutive year pairs**, and separately prepare housing records for **all four quarters of 2025**.

Choose Python for UTF-8 CSV files or Stata for DTA files. Both programs read the same originals and perform the calculations independently. One is enough to use the data. Comparing the two is optional.

### Clone and start with 2025

Install Git and run the following commands in a terminal. To reproduce [Yarpuy](https://github.com/paulcorcuera/Yarpuy) as well, clone both repositories side by side under the same parent directory.

~~~sh
git clone https://github.com/paulcorcuera/ENAHO-Peru.git
cd ENAHO-Peru
~~~

Run the programs from the folder containing [master.py](master.py) and [master.do](master.do). The clone contains code and source inventories. The first run downloads the required files from INEI. Allow space for ZIP archives, extracted DTA files, temporary files and outputs. As a guide, the 79 output files together took about 2.16 GB in Python or 0.99 GB in Stata, excluding the originals.

**With Python 3.11 or 3.12**, create and activate a virtual environment. On macOS or Linux, use `python3` for the first command if that is the name of your interpreter.

~~~sh
python -m venv .venv
~~~

In PowerShell, run `.\.venv\Scripts\Activate.ps1`. In Bash or Zsh, use `source .venv/bin/activate`. Install NumPy and pandas according to [requirements.txt](requirements.txt) and process one year.

~~~sh
python -m pip install -r requirements.txt
python master.py 2025 2025
~~~

**With Stata 17 or later**, start a fresh session, use `cd` to switch to the ENAHO-Peru root directory and run the following command in Stata. The program clears memory at startup.

~~~stata
do master.do 2025 2025
~~~

Downloading from Stata requires Java. On 64-bit Windows, [fetch.do](code/download/fetch.do) installs a portable copy of Python 3.12.10 under `.tools/` after verifying its SHA-256 checksum. On other systems it looks for `python3`. To choose your own Python 3.11 or 3.12 interpreter, set `YARPUY_PYTHON` to its executable path before starting Stata. The helper only downloads, checks and extracts files. Stata performs all merges and calculations. Once the DTA files are extracted, local mode runs offline without Python.

**Check your results.** Look for `hogares_2025`, `survey_2025` and `personas_2025` in `output/python/` with a `.csv` extension or in `output/stata/` with a `.dta` extension. The reference release has 33,702, 115,145 and 83,345 rows, respectively. These are unweighted sample counts.

### Choose the period and files

Both endpoints are inclusive. Repeat the year for a single cross-section. Omitting both years processes the full 2007–2025 range. The default `all` mode prepares annual cross-sections and consecutive year pairs. Request quarterly housing separately. Pick the example you need from one column.

| Goal | Python terminal | Stata session |
|---|---|---|
| Annual cross-sections only | `python master.py 2024 2025 --target annual` | `do master.do 2024 2025 fetch annual` |
| Two cross-sections and their panel | `python master.py 2024 2025` | `do master.do 2024 2025` |
| Panel only, after preparing annual files | `python master.py 2024 2025 --target panel` | `do master.do 2024 2025 fetch panel` |
| All annual and panel files | `python master.py 2007 2025` | `do master.do 2007 2025` |
| Quarterly housing for 2025 | `python master.py 2025 2025 --target quarterly` | `do master.do 2025 2025 fetch quarterly` |

The `panel` target requires at least two consecutive years and both annual `personas` files produced in the same language. The 2024–2025 pair uses the 2021–2025 longitudinal release. Quarterly processing retains nonrespondents and extracts INEI’s routines to `data/raw/trimestral/2025/rutinas/` for Yarpuy’s calculation of the reference minimum income (IMR).

### Obtain and reuse the originals

See the [INEI microdata portal](https://proyectos.inei.gob.pe/microdatos/) or the [survey catalog](https://proyectos.inei.gob.pe/iinei/srienaho/Consulta_encuesta2.asp). The inventories list each file’s URL and the `path` and `extract` locations relative to `data/raw/`.

| Inventory | Inputs |
|---|---|
| [sources.csv](spec/sources.csv) | Annual modules 02 (household members), 03 (education), 04 (health), 05 (employment and earnings) and 34 (household summary, or Sumaria). [variables.txt](spec/variables.txt) lists shared fields. The programs account for changes across years. |
| [panels.csv](spec/panels.csv) | Panel releases identified by their final year. [links.csv](spec/links.csv) specifies each pair’s release, linkage indicator and survey weight. |
| [imr.csv](spec/imr.csv) | Quarterly housing module 01 for 2023–2025 and the 2025 poverty routines. The `quarterly` target processes 2025 only. |

To **download first and process later**, these commands retrieve the two annual surveys and the panel needed for 2024–2025. The final command processes all three offline.

~~~sh
python code/download/fetch.py 2024 2025 spec/sources.csv
python code/download/fetch.py 2025 2025 spec/panels.csv
python master.py 2024 2025 --local
~~~

~~~stata
do code/download/fetch.do 2024 2025 spec/sources.csv
do code/download/fetch.do 2025 2025 spec/panels.csv
do master.do 2024 2025 local
~~~

To download the entire auxiliary IMR inventory, use `python code/download/fetch.py 2023 2025 spec/imr.csv` or `do code/download/fetch.do 2023 2025 spec/imr.csv`. Combine `--local` with `--target annual`, `--target panel` or `--target quarterly`. In Stata, replace `fetch` with `local` in the table above.

- **If you have the ZIP files**, place them in `data/raw/archives/` using the filenames in `path` and run the download step. The [downloader](code/download/fetch.py) reuses and extracts them. It records the URL and SHA-256 in a `.source.json` file next to each ZIP. Only rows with a `sha256` value in the inventory specify a previously verified version.
- **If you have extracted DTA files**, use local mode. The default locations for these examples are `data/raw/2025/`, `data/raw/panel/2021-2025/` and `data/raw/trimestral/2025/t1/` through `t4/`. To use different locations, set `ENAHO_RAW` to the directory containing `2025/` or `raw_2025/` and `ENAHO_PANEL` to the directory containing `2021-2025/` or `PANEL 2021-2025/`. Set these variables before starting your session. Quarterly files go under `ENAHO_RAW/trimestral/2025/`.
- **If a download fails**, check the inventory URL and, in Stata, `.tools/download.log`. You can manually save the original ZIP of the same release at the expected path and rerun the download step. If SHA-256 values differ, check the release, date and variables before replacing any files. If the program finds multiple copies of a DTA in subfolders, keep just one revision in the search path.

### Understand the files and variables

| Example file | Unit of observation and contents |
|---|---|
| `hogares_2025` | One household from the Sumaria. Includes poverty status, household income, poverty lines, survey weight and presence of children under six. |
| `survey_2025` | One person on the full household roster. Includes education, health, employment and Sumaria fields. Each `merge_*` variable is 3 for a match or 1 for a roster-only record. |
| `personas_2025` | One resident aged 14–120 with a valid labor survey weight. Includes labor force status, employment category, formality, earnings, hours, education and survey design variables. |
| `panel_2024_2025` | One person observed in both years, with origin `_o` and destination `_d` variables, the origin survey design and the longitudinal weight `peso`. |
| `hogares_2025_T1` through `hogares_2025_T4` | One household per quarter with month, geography, interview outcome (`result`) and quarterly weight (`factor`). |

**Keys.** The combination `conglome vivienda hogar` identifies a household within a file. Add `codperso` for a person. Read these annual keys and `ubigeo` as strings to preserve leading zeros. Panel keys are numeric because code widths change across releases. To merge the panel with annual files, convert all four annual keys to integers and use the keys for the corresponding year. A person’s identifier can change.

**Interpretation.**

- `anio` and `mes` give the interview year and month. `mes_ref` is the preceding month on Stata’s monthly scale, with January 1960 equal to 0. `ingreso` is monthly income from the main job in current soles. Yarpuy applies the consumer price index (IPC) and compares earnings with Peru’s minimum wage (RMV).
- In `personas`, `peso` equals `fac500a`. `he_estrato` groups domain and stratum, and `he_upm` identifies clusters within strata. `area` is 0 for urban and 1 for rural. The employment module takes precedence for sex, educational attainment and stratum.
- `status` classifies respondents as employed (1), unemployed (2) or outside the labor force (3) using questionnaire responses. `ocu500` preserves INEI’s code. `estado` distinguishes formal wage employees (1), informal wage employees (2), independent workers (3), unpaid family workers (4), the unemployed (5) and those outside the labor force (6). Unclassified cases remain missing.
- In 2024 and 2025 the programs reconstruct `ocupinf` and `emplpsec` from employment and health questions about activity, business registration, size, employment category and employer-funded insurance. `pobre` equals 1 for Sumaria `pobreza` codes 1 and 2.
- Panel records require complete keys, matching sex, an age increase of zero to two years and a positive longitudinal weight. `peso_o` and `peso_d` are cross-sectional weights. For pairs starting in 2020, 2021 or 2022, the programs match all eight keys from the 2020–2024 release to the weights in the 2019–2023 release.

### Verify the outputs and continue in Yarpuy

If you ran both programs on the same originals, use the first line to compare annual and panel files. Run the second line after preparing quarterly files in both languages.

~~~sh
python tests/compare.py 2024 2025
python tests/compare.py 2025 2025 --target quarterly
~~~

The [test](tests/compare.py) compares columns, rows, keys, strings and missing values. For numeric fields it uses absolute tolerance `1e-9` and relative tolerance `1e-11`. Each verified file’s report ends in `OK`. The reference 2024–2025 panel contains 20,343 people.

The [Yarpuy replication guide](https://github.com/paulcorcuera/Yarpuy/blob/main/replication/README.md) uses `personas_2025` to calculate the share of informal workers among employed people living in poverty and the share living in poverty among informal workers.

### License and source

The original code is available under the [MIT License](LICENSE). INEI microdata and routines remain subject to their source terms. Keep the originals and individual-level outputs out of Git. When publishing analyses, identify INEI, ENAHO, the years and modules used, and the code revision you ran.
