#!/usr/bin/env bash
# healthcheck.sh — confere se sites respondem e se o disco não está cheio.
#
# Uso: healthcheck.sh [-u <url>]... [-f <arquivo_de_urls>] [-l <limite_disco_%>] [-t <timeout_s>]
#   -u  URL para testar (pode repetir)
#   -f  arquivo com uma URL por linha (linhas com # são ignoradas)
#   -l  alerta se algum disco passar deste uso em % (padrão: 90)
#   -t  timeout de cada requisição em segundos (padrão: 10)
# Sai com código 1 se algo falhar, para uso em cron ou CI.
set -euo pipefail

LIMIT=90
TIMEOUT=10
URLS=()
FAIL=0

usage() { sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

while getopts ":u:f:l:t:h" opt; do
  case "$opt" in
    u) URLS+=("$OPTARG") ;;
    f) while IFS= read -r line || [[ -n "$line" ]]; do
         line="${line%%#*}"; line="${line//[[:space:]]/}"
         [[ -n "$line" ]] && URLS+=("$line")
       done < "$OPTARG" ;;
    l) LIMIT="$OPTARG" ;;
    t) TIMEOUT="$OPTARG" ;;
    h) usage 0 ;;
    *) usage 1 ;;
  esac
done

for url in "${URLS[@]+"${URLS[@]}"}"; do
  rc=0
  code="$(curl -s -o /dev/null -w '%{http_code}' --max-time "$TIMEOUT" "$url")" || rc=$?
  if (( rc == 0 )) && [[ "$code" =~ ^[23] ]]; then
    printf 'OK    %s (%s)\n' "$url" "$code"
  else
    printf 'FALHA %s (%s, curl=%s)\n' "$url" "${code:-sem resposta}" "$rc"
    FAIL=1
  fi
done

if ! DISCOS="$(df -P -x tmpfs -x devtmpfs | awk 'NR>1 {print $5, $6}')" || [[ -z "$DISCOS" ]]; then
  echo 'FALHA não foi possível ler o uso de disco'
  exit 1
fi

while read -r use mount; do
  pct="${use%\%}"
  if (( pct >= LIMIT )); then
    printf 'FALHA disco %s em %s%% (limite %s%%)\n' "$mount" "$pct" "$LIMIT"
    FAIL=1
  else
    printf 'OK    disco %s em %s%%\n' "$mount" "$pct"
  fi
done <<< "$DISCOS"

exit "$FAIL"
