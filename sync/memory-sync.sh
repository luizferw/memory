#!/usr/bin/env bash
# Sincroniza uma pasta de notas do Basic Memory com o repositório git dela (commit, merge com o remoto, push).
#   memory-sync.sh <pasta> <lado> [dono]
#   lado: nome que aparece nos commits (ex.: vps, local)
#   dono: uid:gid para devolver a posse dos arquivos depois do pull (ex.: 1000:1000, o usuário do container Docker)
# Conflito na mesma nota: fica a versão do outro lado e a deste lado vira uma cópia
# "<nome> (conflito <lado> <data>).md" ao lado. Nada se perde.
# Saída: uma linha "ok ..." ou "conflito <arquivos>" ou "erro ...".
set -u
DIR="$1"; LADO="${2:-local}"; DONO="${3:-}"
cd "$DIR" || { echo "erro pasta $DIR"; exit 1; }
export GIT_TERMINAL_PROMPT=0
git config core.quotepath false

git add -A
if ! git diff --cached --quiet; then
  git commit -q -m "$LADO: $(git diff --cached --name-only | head -3 | paste -sd ' ' -)" || { echo "erro commit"; exit 1; }
fi

# Primeira vez (repositório remoto vazio): só envia.
if ! git ls-remote --exit-code -q origin main >/dev/null 2>&1; then
  git push -q origin HEAD:main 2>/dev/null && { echo "ok primeiro envio"; exit 0; }
fi
git fetch -q origin main 2>/dev/null || { echo "erro fetch"; exit 2; }
conflitos=""
if ! git merge -q --no-edit -m "$LADO: junta com o outro lado" origin/main >/dev/null 2>&1; then
  data=$(date +%Y-%m-%d-%H%M)
  while IFS= read -r f; do
    base="${f%.md}"
    if git cat-file -e ":2:$f" 2>/dev/null; then git show ":2:$f" > "$base (conflito $LADO $data).md"; fi
    if git cat-file -e ":3:$f" 2>/dev/null; then git checkout -q --theirs -- "$f"; else git rm -q -- "$f"; fi
    conflitos="$conflitos $f"
  done < <(git diff --name-only --diff-filter=U)
  git add -A
  git commit -q --no-edit -m "$LADO: conflito em$conflitos (cópia guardada)" || { echo "erro merge"; exit 3; }
fi

if [ "$(git rev-list --count origin/main..HEAD)" != "0" ]; then
  git push -q origin HEAD:main 2>/dev/null || { echo "erro push"; exit 4; }
fi
[ -n "$DONO" ] && chown -R "$DONO" . 2>/dev/null
if [ -n "$conflitos" ]; then echo "conflito$conflitos"; else echo "ok $(git rev-parse --short HEAD)"; fi
