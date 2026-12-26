# ENAHO Perú

Dos programas independientes preparan microdatos nominales de la Encuesta Nacional de Hogares del [INEI](https://proyectos.inei.gob.pe/microdatos/). Cubren las 19 encuestas anuales de 2007 a 2025 y los 18 pares de años consecutivos. El código, los inventarios de descarga y las pruebas se pueden compartir. Los ZIP, los archivos descomprimidos y los resultados individuales se guardan solo en el equipo de quien replica.

## Primera ejecución

Abra la raíz de este repositorio como directorio de trabajo. Pruebe primero una encuesta anual. Para reproducir también un panel, seleccione al menos dos años consecutivos. Los ejemplos siguientes son alternativas.

### Stata 17 o posterior

```stata
do master.do 2025 2025
do master.do 2024 2025
do master.do 2007 2025
```

En Windows de 64 bits basta instalar Stata con Java. La primera descarga usa una copia portátil de Python 3.12.10 verificada con SHA-256 en `.tools/`, exclusivamente para transferir y descomprimir los originales. En otros sistemas se usa `python3`. También se puede indicar un ejecutable con la variable de entorno `YARPUY_PYTHON`. Stata hace todas las uniones, cálculos y validaciones y escribe `output/stata/*.dta`. Con los originales ya descomprimidos, el modo local funciona enteramente en Stata y sin conexión.

### Python 3.11 o 3.12

```sh
python -m pip install -r requirements.txt
python master.py 2025 2025
python master.py 2024 2025
python master.py 2007 2025
```

El programa usa pandas y NumPy, lee los archivos DTA originales y escribe `output/python/*.csv` en UTF-8. No requiere Stata. Las dos rutas usan el mismo inventario y reutilizan los originales. La ejecución completa lee varios gigabytes por año y requiere espacio para los ZIP, los módulos extraídos y los resultados.

### Reutilización de archivos locales

```stata
do master.do 2024 2025 local annual
do master.do 2024 2025 local panel
```

```sh
python master.py 2024 2025 --local --target annual
python master.py 2024 2025 --local --target panel
```

Se puede omitir el último argumento para ejecutar ambas etapas. La etapa `panel` necesita los archivos anuales de personas producidos por el mismo lenguaje. Sin años indicados, ambos programas procesan 2007–2025.

La descarga deja los archivos en `data/raw/AAAA/` y `data/raw/panel/AAAA-BBBB/`. Para aprovechar otra colección local descomprimida, defina `ENAHO_RAW` (contiene `AAAA` o `raw_AAAA`) y `ENAHO_PANEL` (contiene `AAAA-BBBB` o `PANEL AAAA-BBBB`) antes de abrir Stata o Python y use el modo local. Los módulos pueden tener subdirectorios. Si existen dos copias anidadas del mismo archivo, deje una única edición identificable.

## Productos

Cada nombre se completa con la extensión del lenguaje elegido.

| Archivo | Unidad y llave dentro de cada archivo | Contenido |
|---|---|---|
| `hogares_AAAA` | Hogar, `conglome vivienda hogar` | Sumaria, pobreza, ingresos del hogar, factor, líneas y presencia de menores de seis años |
| `survey_AAAA` | Miembro, llave del hogar más `codperso` | Padrón completo, módulos de educación, salud, empleo y sumaria. `merge_*` vale 3 si hubo cruce y 1 en caso contrario |
| `personas_AAAA` | Residente de 14 a 120 años con factor laboral válido, misma llave de persona | Variables anteriores y medidas armonizadas de actividad, categoría, formalidad, ingresos, horas, educación y diseño |
| `panel_AAAA_BBBB` | Misma persona en dos entrevistas, llave de origen `_o` y de destino `_d` | Características de ambos años, diseño de origen y `peso` longitudinal específico del par |

Lea las cuatro claves anuales y `ubigeo` como texto para conservar ceros a la izquierda. Las claves del panel son numéricas porque las ediciones longitudinales cambian el ancho de los códigos. Convierta las claves anuales a enteros antes de unirlas al panel y use todas las columnas de la llave en cada año.

- `anio` y `mes` indican la entrevista. `mes_ref` es el mes anterior en la escala mensual de Stata, con enero de 1960 igual a 0. `ingreso` mide soles corrientes mensuales de la ocupación principal. Las conversiones por IPC y RMV se aplican en el análisis posterior.
- `peso` en personas corresponde a `fac500a`. `he_estrato` agrupa dominio y estrato, y `he_upm` identifica conglomerados dentro del estrato. `area` vale 0 en zonas urbanas y 1 en rurales. Se usan las respuestas del módulo de empleo para educación, sexo y estrato cuando difieren entre entrevistas.
- `status` distingue ocupado (1), desocupado (2) e inactivo (3) según el cuestionario. `ocu500` conserva el indicador del INEI. `estado` distingue asalariado formal (1), asalariado informal (2), independiente (3), familiar sin pago (4), desocupado (5) e inactivo (6). Los casos sin clasificar quedan vacíos.
- En 2024 y 2025 se reconstruyen `ocupinf` y `emplpsec` a partir de empleo y salud. La especificación usa actividad, registro de la unidad, tamaño, categoría laboral y seguro financiado por el empleador. `pobre` vale 1 para los códigos 1 y 2 de `pobreza` de la Sumaria anual.
- En el panel se requieren claves completas, coincidencia de sexo, cambio de edad de cero a dos años y factor longitudinal positivo. `peso_o` y `peso_d` conservan los factores transversales. Para los pares con origen entre 2020 y 2022 se cruzan las ocho claves de los enlaces de 2020–24 con los factores publicados en 2019–23.

## Vivienda por trimestre de 2025

Para preparar las bases de vivienda que utiliza el ingreso mínimo referencial ejecute una de las dos opciones.

~~~stata
do master.do 2025 2025 fetch quarterly
~~~

~~~sh
python master.py 2025 2025 --target quarterly
~~~

Cada `hogares_2025_T1` a `hogares_2025_T4` conserva código de hogar, mes, geografía, resultado de entrevista y factor trimestral del módulo 01. Se incluye la no respuesta. El archivo de rutinas del INEI queda descomprimido en `data/raw/trimestral/2025/rutinas` para que [Yarpuy](https://github.com/paulcorcuera/Yarpuy) pueda leer el IPC por ciudad. Los dos programas dejan los precios sin transformar. Al completar las dos rutas, `python tests/compare.py 2025 2025 --target quarterly` verifica las cuatro bases.

## Procedencia y verificación

[Encuestas del INEI](https://proyectos.inei.gob.pe/iinei/srienaho/Consulta_encuesta2.asp) permite consultar las ediciones anuales y de panel. [sources.csv](spec/sources.csv) enumera los módulos 02, 03, 04, 05 y 34. [panels.csv](spec/panels.csv) identifica la edición longitudinal por su último año. [links.csv](spec/links.csv) especifica el indicador y el ponderador de cada par. [variables.txt](spec/variables.txt) enumera los campos comunes. Los programas incorporan las diferencias por año en el momento de la lectura.

El descargador registra URL y SHA-256 de cada ZIP local. Solo los archivos con huella en el inventario están fijados a una versión previamente comprobada. Si cambia una fuente, compruebe la edición, la fecha y las variables antes de actualizar el inventario. [imr.csv](spec/imr.csv) es un inventario auxiliar para el análisis del ingreso mínimo referencial. Se descarga por separado con `do code/download/fetch.do 2023 2025 spec/imr.csv` o `python code/download/fetch.py 2023 2025 spec/imr.csv`.

Después de ejecutar ambas rutas con los mismos originales, compare todas las filas y columnas con `python tests/compare.py 2024 2025`. La prueba exige igualdad de claves, esquema, cadenas y faltantes, y compara los números con tolerancia absoluta de 1e-9 y relativa de 1e-11. Para la edición 2025 se obtuvieron 33 702 hogares, 115 145 miembros y 83 345 personas en edad de trabajar con factor válido. El par 2024–25 contiene 20 343 personas.
