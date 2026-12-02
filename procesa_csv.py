"""Convierte la salida CSV de Tabula en filas para una de las actas."""

import csv
import io
import sys


# Posiciones de las asignaturas pendientes tras añadir Curso y Grupo.
PENDIENTES = {"1ESO": (), "2ESO": (5,), "3ESO": (5, 6), "4ESO": (6, 7, 8)}
# Correspondencia de ámbitos PMAR, con índices desde cero. El campo 8 de
# la fila de origen no tiene columna de destino en la cabecera de 3ESO.
PMAR = (
    0, 1, 2, 3, 4, 5, 6, 10, 11, 10, 11, 8, 9, 8, 9, 12, 13, 14,
    "MAP", 10, 11, 15, 16, 17, 18, 19, 20, 21, 24, 25, 26, 22, 23, 8, 9, 27,
    28, 29,
)


def convertir(entrada, salida, curso, grupo, columnas):
    lector = csv.reader(entrada, strict=True)
    escritor = csv.writer(salida)
    es_pmar = curso == "3ESO" and grupo == "3ESOG"
    esperadas = 30 if es_pmar else columnas
    filas = 0

    for campos in lector:
        orden = campos[0].lstrip(" \t") if campos else ""
        if not orden or orden[0] not in "0123456789":
            continue

        fila = [curso, grupo, *campos]
        if len(fila) != esperadas:
            raise ValueError(
                f"línea {lector.line_num}: {len(campos)} campos en Tabula, "
                f"se esperaban {esperadas - 2}"
            )
        for posicion in PENDIENTES[curso]:
            if fila[posicion] == "":
                fila[posicion] = "0"
        if es_pmar:
            fila = [fila[indice] if isinstance(indice, int) else indice for indice in PMAR]
        escritor.writerow(fila)
        filas += 1

    if not filas:
        raise ValueError("Tabula no devolvió filas numeradas")


if __name__ == "__main__":
    _, curso, grupo, columnas = sys.argv
    with io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8-sig", newline="") as entrada:
        with io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", newline="") as salida:
            try:
                convertir(entrada, salida, curso, grupo, int(columnas))
            except (csv.Error, ValueError) as error:
                print(error, file=sys.stderr)
                sys.exit(1)
