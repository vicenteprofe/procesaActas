#!/bin/bash
# Script creado por Vicente Martínez.
# Extrae las actas de evaluación en PDF a CSV.

set -euo pipefail

uso() {
  printf 'Uso: %s [ordinaria|extraordinaria]\n' "${0##*/}"
}

error() {
  printf 'Error: %s\n' "$*" >&2
  exit 1
}

if (( $# > 1 )); then
  uso >&2
  exit 2
fi

case ${1-ordinaria} in
  ordinaria|Ordinaria) convocatoria=ConvocatoriaOrdinaria ;;
  extraordinaria|Extraordinaria) convocatoria=ConvocatoriaExtraordinaria ;;
  -h|--help) uso; exit 0 ;;
  *) uso >&2; exit 2 ;;
esac

[[ -d $convocatoria ]] || error "No existe la carpeta $convocatoria."
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
jar='tabula-1.0.2-jar-with-dependencies.jar'
tabula="$PWD/libs/ScriptTabula/$jar"
if [[ ! -r $tabula ]]; then
  tabula="$script_dir/$jar"
fi
[[ -f $tabula && -r $tabula ]] || error "No se encuentra el JAR de Tabula."
command -v java >/dev/null || error "Se necesita Java."
command -v python3 >/dev/null || error "Se necesita Python 3."

cabeceras=(
  'Curso,Grupo,Orden,Alumno,Repetidor,BG_CAL,BG_NOTA,GH_CAL,GH_NOTA,LCL_CAL,LCL_NOTA,MAT_CAL,MAT_NOTA,PLE,PLE_CAL,PLE_NOTA,EF_CAL,EF_NOTA,RELVE,RELVE_CAL,RELVE_NOTA,MUS_CAL,MUS_NOTA,TEC_CAL,TEC_NOTA,VLL_CAL,VLL_NOTA,LCA,LCA_CAL,LCA_NOTA'
  'Curso,Grupo,Orden,Alumno,Repetidor,PTE_1,FQ_CAL,FQ_NOTA,GH_CAL,GH_NOTA,LCL_CAL,LCL_NOTA,MAT_CAL,MAT_NOTA,PLE,PLE_CAL,PLE_NOTA,EF_CAL,EF_NOTA,RELVE,RELVE_CAL,RELVE_NOTA,MUS_CAL,MUS_NOTA,TEC_CAL,TEC_NOTA,EPVA_CAL,EPVA_NOTA,VLL_CAL,VLL_NOTA,LCA,LCA_CAL,LCA_NOTA'
  'Curso,Grupo,Orden,Alumno,Repetidor,PTE_1,PTE_2,BG_CAL,BG_NOTA,FQ_CAL,FQ_NOTA,GH_CAL,GH_NOTA,LCL_CAL,LCL_NOTA,PLE,PLE_CAL,PLE_NOTA,MAT,MAT_CAL,MAT_NOTA,EF_CAL,EF_NOTA,RELVE,RELVE_CAL,RELVE_NOTA,MUS_CAL,MUS_NOTA,ESP,ESP_CAL,ESP_NOTA,EPVA_CAL,EPVA_NOTA,VLL_CAL,VLL_NOTA,LCA,LCA_CAL,LCA_NOTA'
  'Curso,Grupo,Orden,Alumno,Opcion,Repetidor,PTE_1,PTE_2,PTE_3,GH_CAL,GH_NOTA,LCL_CAL,LCL_NOTA,PLE,PLE_CAL,PLE_NOTA,MAT,MAT_CAL,MAT_NOTA,TR1,TR1_CAL,TR1_NOTA,TR2,TR2_CAL,TR2_NOTA,EF_CAL,EF_NOTA,RELVE,RELVE_CAL,RELVE_NOTA,OPCA,OPCA_CAL,OPCA_NOTA,OPCB,OPCB_CAL,OPCB_NOTA,VLL_CAL,VLL_NOTA'
)

# Los archivos temporales se crean en la convocatoria para poder publicar
# cada CSV con un renombrado atómico dentro del mismo sistema de archivos.
umask 077
temporal=$(mktemp -d "$convocatoria/.procesaActas.XXXXXXXX")
trap 'rm -rf -- "$temporal"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
shopt -s nullglob
resultados=()

for indice in "${!cabeceras[@]}"; do
  curso="$((indice + 1))ESO"
  pdfs=("$convocatoria/$curso/"*.pdf)
  (( ${#pdfs[@]} > 0 )) || continue

  salida="Actas$curso.csv"
  [[ ! -d $convocatoria/$salida ]] || error "$convocatoria/$salida es un directorio."
  printf '%s\r\n' "${cabeceras[indice]}" > "$temporal/$salida"
  separadores="${cabeceras[indice]//[^,]/}"
  numero_columnas=$(("${#separadores}" + 1))

  for pdf in "${pdfs[@]}"; do
    nombre=${pdf##*/}
    nombre=${nombre%.pdf}
    # El identificador del grupo es el último componente del nombre.
    grupo=${nombre##*[[:blank:]]}
    [[ -n $grupo ]] || error "No se puede identificar el grupo de $pdf."
    printf 'Procesando grupo %s...\n' "$grupo"
    java -Dfile.encoding=UTF-8 -Dstdout.encoding=UTF-8 -jar "$tabula" -d -l -p all "$pdf" \
      > "$temporal/tabula.csv" || error "Tabula no pudo procesar $pdf."

    destino=$salida
    if [[ $curso == 3ESO && $grupo == 3ESOG ]]; then
      destino=pmar.csv
    fi
    python3 "$script_dir/procesa_csv.py" "$curso" "$grupo" "$numero_columnas" \
      < "$temporal/tabula.csv" >> "$temporal/$destino" \
      || error "La tabla de $pdf no tiene el formato esperado."
  done

  if [[ $curso == 3ESO && -f $temporal/pmar.csv ]]; then
    cat -- "$temporal/pmar.csv" >> "$temporal/$salida"
  fi
  resultados+=("$salida")
done

(( ${#resultados[@]} > 0 )) || error "No hay archivos PDF en $convocatoria."
for salida in "${resultados[@]}"; do
  mv -f -- "$temporal/$salida" "$convocatoria/$salida"
done
