# ProcesaActas

Script de Vicente Martínez para extraer las tablas de las actas de evaluación en PDF y guardarlas como CSV.

## Requisitos

- Bash, Java y Python 3. Se ha comprobado la extracción con Java 17 y 25 y Tabula 1.0.2.
- El JAR de Tabula incluido junto al script. Si existe un JAR con el mismo nombre en
  `libs/ScriptTabula` dentro del directorio de trabajo, se usa esa copia.

## Uso

Ejecuta el script desde la carpeta que contiene `ConvocatoriaOrdinaria` o
`ConvocatoriaExtraordinaria`. Esas carpetas tienen un subdirectorio por curso
(`1ESO`, `2ESO`, `3ESO`, `4ESO`). El grupo es la última parte del nombre
del PDF antes de `.pdf`, por ejemplo `Acta final 3ESOG.pdf`.

~~~sh
bash /ruta/a/procesaActas.sh              # ordinaria
bash /ruta/a/procesaActas.sh extraordinaria
bash /ruta/a/procesaActas.sh --help
~~~

También se admiten `Ordinaria` y `Extraordinaria`.

## Salida

El script escribe `Actas1ESO.csv` a `Actas4ESO.csv` en la carpeta de la
convocatoria. Procesa los cursos que contienen PDF y deja intacto el CSV de
cualquier curso sin archivos. Una convocatoria inexistente o sin PDF se
notifica como error.

Se conservan las filas numeradas y las cabeceras por curso. Si un PDF carece
de esas filas o Tabula extrae un número inesperado de columnas, el script
indica el archivo que falló. Los CSV finales se reemplazan uno a uno
después de validar todos los PDF de la convocatoria. Los campos vacíos de
asignaturas pendientes (`PTE_*`) se guardan como cero. Los demás campos
vacíos se conservan. Para el grupo PMAR `3ESOG` se mantiene la
correspondencia de ámbitos a asignaturas y se alinea con la cabecera de 3ESO.

## Pruebas

~~~sh
bash -n procesaActas.sh
shellcheck procesaActas.sh
python3 -m unittest discover -s tests -v
~~~
