#!/usr/bin/env bash
# Roda memory-sync.sh em laço (serviço systemd no servidor). Configuração por ambiente:
#   MEMORY_NOTES_DIR       pasta das notas (repositório git)                       obrigatório
#   MEMORY_SYNC_SIDE       nome do lado nos commits (ex.: vps)                     padrão: hostname
#   MEMORY_SYNC_OWNER      uid:gid para devolver a posse depois do pull            opcional
#   MEMORY_SYNC_INTERVAL   segundos entre sincronizações                           padrão: 300
# Só registra no log (stdout) o que não for "ok".
HERE="$(cd "$(dirname "$0")" && pwd)"
: "${MEMORY_NOTES_DIR:?defina MEMORY_NOTES_DIR}"
SIDE="${MEMORY_SYNC_SIDE:-$(hostname)}"
INTERVAL="${MEMORY_SYNC_INTERVAL:-300}"
while true; do
  r=$("$HERE/memory-sync.sh" "$MEMORY_NOTES_DIR" "$SIDE" "${MEMORY_SYNC_OWNER:-}" 2>&1 | tail -1)
  case "$r" in ok*) ;; *) echo "$(date -Is) $r";; esac
  sleep "$INTERVAL"
done
