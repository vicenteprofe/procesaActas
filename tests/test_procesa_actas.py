import csv
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "procesaActas.sh"
BASH = os.environ.get("PROCESA_BASH", "bash")


class ProcesaActasTests(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory(prefix="actas sintéticas ")
        self.addCleanup(temporal.cleanup)
        self.directorio = Path(temporal.name)
        self.ordinaria = self.directorio / "ConvocatoriaOrdinaria"
        self.extraordinaria = self.directorio / "ConvocatoriaExtraordinaria"
        self.ordinaria.mkdir()
        self.extraordinaria.mkdir()

        binario = self.directorio / "bin"
        binario.mkdir()
        self.crear_comando(binario / "python3", f'exec {shlex.quote(Path(sys.executable).as_posix())} "$@"')
        self.crear_comando(
            binario / "java",
            'for argumento; do archivo=$argumento; done\n'
            '[[ $archivo != *fallo* ]] || exit 23\n'
            '[[ -f $4 ]] || exit 24\n'
            'cat -- "$archivo"',
        )
        self.entorno = dict(
            os.environ, PATH=str(binario) + os.pathsep + os.environ["PATH"],
            LC_ALL="C.UTF-8", PYTHONIOENCODING="utf-8",
        )

    @staticmethod
    def crear_comando(archivo, contenido):
        archivo.write_text(f"#!/bin/bash\n{contenido}\n", encoding="utf-8", newline="\n")
        archivo.chmod(0o755)

    @staticmethod
    def crear_pdf_simulado(convocatoria, curso, nombre, campos):
        carpeta = convocatoria / curso
        carpeta.mkdir(exist_ok=True)
        with (carpeta / nombre).open("w", encoding="utf-8", newline="") as archivo:
            escritor = csv.writer(archivo)
            escritor.writerow(["Encabezado de Tabula"])
            escritor.writerow(campos)

    def ejecutar(self, *argumentos, codigo=0):
        proceso = subprocess.run(
            [BASH, SCRIPT.as_posix(), *argumentos],
            cwd=self.directorio, env=self.entorno,
            capture_output=True, encoding="utf-8", timeout=30,
        )
        self.assertEqual(proceso.returncode, codigo, proceso.stdout + proceso.stderr)
        return proceso

    @staticmethod
    def leer_csv(archivo):
        with archivo.open(encoding="utf-8", newline="") as entrada:
            return list(csv.reader(entrada))

    def comprobar_limpieza(self):
        self.assertFalse(list(self.ordinaria.glob(".procesaActas.*")))

    def test_ayuda_y_argumentos_invalidos(self):
        for ayuda in ("-h", "--help"):
            self.assertIn("ordinaria|extraordinaria", self.ejecutar(ayuda).stdout)
        for argumentos in (("otra",), ("ordinaria", "extra"), ("",)):
            self.assertIn("Uso:", self.ejecutar(*argumentos, codigo=2).stderr)

    def test_carpetas_ausentes_y_vacias_conservan_resultados(self):
        anterior = self.ordinaria / "Actas1ESO.csv"
        anterior.write_bytes(b"resultado anterior\n")
        self.assertIn("No hay archivos PDF", self.ejecutar(codigo=1).stderr)
        self.assertEqual(anterior.read_bytes(), b"resultado anterior\n")
        self.comprobar_limpieza()
        self.extraordinaria.rmdir()
        self.assertIn("No existe la carpeta", self.ejecutar("extraordinaria", codigo=1).stderr)

    def test_convocatoria_y_campos_csv(self):
        nombre = 'Fictícia, "Caso"; línea 1\nlínea 2'
        anterior = self.extraordinaria / "Actas1ESO.csv"
        anterior.write_bytes(b"resultado anterior\n")
        campos = [" 7", nombre, "", "", *["5"] * 27]
        self.crear_pdf_simulado(self.extraordinaria, "2ESO", "-Acta & ñ 2ESOÁ.pdf", campos)
        for opcion in ("extraordinaria", "Extraordinaria"):
            self.ejecutar(opcion)
            cabecera, fila = self.leer_csv(self.extraordinaria / "Actas2ESO.csv")
            self.assertEqual(len(fila), len(cabecera))
            self.assertEqual(fila[:6], ["2ESO", "2ESOÁ", " 7", nombre, "", "0"])
            self.assertEqual(anterior.read_bytes(), b"resultado anterior\n")
            self.assertFalse((self.ordinaria / "Actas2ESO.csv").exists())

    def test_pmar_reordena_ambitos_y_solo_coincide_con_el_grupo(self):
        nombre = 'Caso, "PMAR"'
        normal = ["1", "3ESOG en un campo", *["N"] * 34]
        pmar = ["2", nombre, *[str(n) for n in range(5, 31)]]
        self.crear_pdf_simulado(self.ordinaria, "3ESO", "a 3ESOG.pdf", pmar)
        self.crear_pdf_simulado(self.ordinaria, "3ESO", "b 3ESOH.pdf", normal)
        self.ejecutar()
        cabecera, fila_normal, fila_pmar = self.leer_csv(self.ordinaria / "Actas3ESO.csv")
        self.assertEqual(fila_normal, ["3ESO", "3ESOH", *normal])
        self.assertEqual(len(fila_pmar), len(cabecera))
        self.assertEqual(fila_pmar[3], nombre)
        self.assertEqual(fila_pmar[7:21], ["11", "12", "11", "12", "9", "10", "9", "10",
                                          "13", "14", "15", "MAP", "11", "12"])
        self.assertEqual(fila_pmar[cabecera.index("MAT")], "MAP")
        self.assertEqual(fila_pmar[cabecera.index("LCA_NOTA")], "30")

    def test_cuarto_conserva_la_opcion_y_los_valores_de_pendientes(self):
        campos = ["1", "Caso sintético", "Opción A", "", "", "1", "", *["5"] * 29]
        self.crear_pdf_simulado(self.ordinaria, "4ESO", "Acta 4ESOA.pdf", campos)
        self.ejecutar("Ordinaria")
        cabecera, fila = self.leer_csv(self.ordinaria / "Actas4ESO.csv")
        self.assertEqual(len(fila), len(cabecera))
        self.assertEqual(fila[:9], ["4ESO", "4ESOA", "1", "Caso sintético", "Opción A", "", "0", "1", "0"])

    def test_fallo_de_tabula_o_csv_invalido_no_publica_resultados(self):
        for nombre, campos in (
            ("fallo 2ESOA.pdf", ["1", *["5"] * 29]),
            ("corta 2ESOA.pdf", ["1", "incompleta"]),
            ("sin filas 2ESOA.pdf", ["no hay filas numeradas"]),
        ):
            with self.subTest(nombre=nombre):
                anterior = self.ordinaria / "Actas1ESO.csv"
                anterior.write_bytes(b"resultado anterior\n")
                self.crear_pdf_simulado(self.ordinaria, "1ESO", "Acta 1ESOA.pdf", ["1", *["5"] * 27])
                self.crear_pdf_simulado(self.ordinaria, "2ESO", nombre, campos)
                self.assertIn(nombre, self.ejecutar(codigo=1).stderr)
                self.assertEqual(anterior.read_bytes(), b"resultado anterior\n")
                self.assertFalse((self.ordinaria / "Actas2ESO.csv").exists())
                self.comprobar_limpieza()
                (self.ordinaria / "2ESO" / nombre).unlink()


if __name__ == "__main__":
    unittest.main()
