#!/usr/bin/env bash
# Espera a que termine alguno de los kernels dados; si hay cola (archivo cola.txt), sube el siguiente.
# Uso: bash train/exp/v4/esperar.sh r1a r1b   → sale cuando TODOS los dados terminaron (o uno falla)
cd "$(dirname "$0")/../../.."
K=.venv/Scripts/kaggle.exe
pend=("$@")
while [ ${#pend[@]} -gt 0 ]; do
  sleep 60
  nuevo=()
  for r in "${pend[@]}"; do
    s=$($K kernels status patrickjaeroock/hiapucp-v4-$r 2>&1 | tr -d '\r')
    case "$s" in
      *COMPLETE*) echo "$(date +%H:%M) $r COMPLETE"
         mkdir -p train/exp/v4/$r/salida
         $K kernels output patrickjaeroock/hiapucp-v4-$r -p train/exp/v4/$r/salida -o >/dev/null 2>&1
         if [ -s train/exp/v4/cola.txt ]; then
           sig=$(head -1 train/exp/v4/cola.txt); sed -i '1d' train/exp/v4/cola.txt
           $K kernels push -p train/exp/v4/$sig && echo "$(date +%H:%M) subido $sig"
         fi ;;
      *ERROR*|*CANCEL*) echo "$(date +%H:%M) $r FALLÓ: $s"; exit 1 ;;
      *) nuevo+=("$r") ;;
    esac
  done
  pend=("${nuevo[@]}")
done
echo fin
