#!/usr/bin/env bash
# backup.sh — cria um .tar.gz de uma pasta, gera o SHA-256 e mantém só os N backups mais recentes.
#
# Uso: backup.sh -s <pasta_origem> -d <pasta_destino> [-k <quantos_manter>] [-n]
#   -s  pasta a ser copiada (obrigatório)
#   -d  pasta onde os backups ficam (obrigatório)
#   -k  quantos backups manter (padrão: 7)
#   -n  simulação: mostra o que faria sem gravar nada
set -euo pipefail

KEEP=7
DRY_RUN=0
SRC=""
DEST=""

log() { printf '[%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*"; }
die() { log "ERRO: $*" >&2; exit 1; }
usage() { sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

while getopts ":s:d:k:nh" opt; do
  case "$opt" in
    s) SRC="$OPTARG" ;;
    d) DEST="$OPTARG" ;;
    k) KEEP="$OPTARG" ;;
    n) DRY_RUN=1 ;;
    h) usage 0 ;;
    :) die "a opção -$OPTARG precisa de um valor" ;;
    *) usage 1 ;;
  esac
done

[[ -n "$SRC" && -n "$DEST" ]] || usage 1
[[ -d "$SRC" ]] || die "pasta de origem não existe: $SRC"
[[ "$KEEP" =~ ^[1-9][0-9]*$ ]] || die "-k precisa ser um inteiro positivo"

SRC="$(cd "$SRC" && pwd -P)"  # -P resolve links simbólicos (ex.: /var/www/current)
NAME="$(basename "$SRC")"
STAMP="$(date '+%Y%m%d-%H%M%S')"
ARCHIVE="$DEST/${NAME}-${STAMP}.tar.gz"

if (( DRY_RUN )); then
  log "[simulação] criaria $ARCHIVE a partir de $SRC (mantendo $KEEP)"
  exit 0
fi

mkdir -p "$DEST"
DEST="$(cd "$DEST" && pwd -P)"
ARCHIVE="$DEST/${NAME}-${STAMP}.tar.gz"
case "$DEST/" in
  "$SRC"/*) die "o destino não pode ficar dentro da origem ($DEST)" ;;
esac

# Reserva o nome de forma atômica (noclobber): duas execuções no mesmo segundo não se sobrescrevem.
( set -C; : > "$ARCHIVE" ) 2>/dev/null || die "já existe um backup com este nome: $ARCHIVE"
log "Compactando $SRC -> $ARCHIVE"
tar -czf "$ARCHIVE" -C "$(dirname "$SRC")" "$NAME" || { rm -f -- "$ARCHIVE"; die "falha ao compactar $SRC"; }
( cd "$DEST" && sha256sum "$(basename "$ARCHIVE")" > "$(basename "$ARCHIVE").sha256" )
log "Backup criado ($(du -h "$ARCHIVE" | cut -f1)) e checksum gravado"

# Rotação: o carimbo AAAAMMDD-HHMMSS no nome faz a ordem alfabética ser a cronológica,
# então o glob (já ordenado) traz os mais antigos primeiro.
shopt -s nullglob
ALL=()
for f in "$DEST"/"${NAME}"-*.tar.gz; do
  # Só entra na rotação o que tem exatamente o carimbo AAAAMMDD-HHMMSS (evita apagar "site-2025-...").
  [[ "$(basename "$f")" =~ ^.+-[0-9]{8}-[0-9]{6}\.tar\.gz$ && "$(basename "$f")" == "${NAME}"-????????-??????.tar.gz ]] && ALL+=("$f")
done
EXCESS=$(( ${#ALL[@]} - KEEP ))
for (( i = 0; i < EXCESS; i++ )); do
  f="${ALL[i]}"
  rm -f -- "$f" "$f.sha256"
  log "Removido backup antigo: $(basename "$f")"
done
log "Concluído. Backups mantidos: $(( ${#ALL[@]} - (EXCESS > 0 ? EXCESS : 0) ))"
