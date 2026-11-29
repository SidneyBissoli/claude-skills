#!/bin/bash
# Download CVM open-data zips into a cache dir, resuming until the size matches Content-Length
# (the machine's proxy cuts long transfers). Usage: baixa_cvm.sh <cache> <KIND:YEAR> ...
cache=$1; shift; mkdir -p "$cache"
for ky in "$@"; do
  k=${ky%%:*}; y=${ky##*:}; lk=$(echo $k | tr A-Z a-z)
  url="https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/$k/DADOS/${lk}_cia_aberta_$y.zip"; f="$cache/${lk}_cia_aberta_$y.zip"
  len=$(curl -sIL -m 30 "$url" | grep -i content-length | tail -1 | tr -dc 0-9)
  [ -z "$len" ] && { echo "sem arquivo $url"; continue; }
  for i in $(seq 1 40); do
    have=$(stat -c %s "$f" 2>/dev/null || echo 0)
    [ "$have" = "$len" ] && break
    [ "$have" -gt "$len" ] && rm -f "$f"
    curl -s -m 120 -C - -o "$f" "$url"
  done
  echo "$f $(stat -c %s "$f") / $len"
done
