"""Ferramenta usage_stats: estatística de uso do Basic Memory a partir do log JSONL (sem conteúdo de nota).

Configuração por ambiente (mesmo código no servidor e no PC):
- BASIC_MEMORY_USAGE_LOG: log deste servidor (ver usage_log.py).
- BASIC_MEMORY_USAGE_EXTRA: outros logs para juntar (caminhos separados por os.pathsep), por exemplo a cópia do log
  do outro servidor; o cliente dessas linhas aparece com o prefixo "outro/".
- BASIC_MEMORY_NOTES_ROOTS: pastas de notas para listar as nunca lidas ("nome=caminho" separados por os.pathsep).
  Sem ela, usa cada subpasta de /app/data (o layout da imagem Docker).
O prefixo de ferramenta (BASIC_MEMORY_TOOL_PREFIX, ex.: "memory_") é ignorado nas contagens.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from basic_memory.mcp.server import mcp
from basic_memory.mcp.usage_log import USAGE_FILE

_READ_TOOLS = {"read_note", "view_note", "fetch", "read_content"}
_SEARCH_TOOLS = {"search_notes", "search", "build_context", "recent_activity"}
_WRITE_TOOLS = {"write_note", "edit_note", "delete_note", "move_note"}
# Chamadas que não são uso de agente: as buscas do hook de recall e o aquecimento do servidor local.
_IGNORED_CLIENTS = {"witt-prompt-recall", "memory-warmup"}


def _slug(text: str) -> str:
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def _tool_name(name: str) -> str:
    prefix = os.environ.get("BASIC_MEMORY_TOOL_PREFIX", "")
    if prefix and name.startswith(prefix + "_"):
        return name[len(prefix) + 1 :]
    return name


def _sources() -> list[tuple[Path, str]]:
    out = [(USAGE_FILE, "")]
    for p in filter(None, os.environ.get("BASIC_MEMORY_USAGE_EXTRA", "").split(os.pathsep)):
        out.append((Path(p), "outro/"))
    return out


def _roots() -> list[tuple[str, Path]]:
    env = os.environ.get("BASIC_MEMORY_NOTES_ROOTS", "")
    if env:
        out = []
        for item in filter(None, env.split(os.pathsep)):
            name, _, path = item.partition("=")
            out.append((name, Path(path)))
        return out
    base = Path("/app/data")
    return [(p.name, p) for p in base.glob("*/") if p.is_dir() and not p.name.startswith(".")]


@mcp.tool(
    title="Usage Stats",
    description=(
        "Estatística de uso do Basic Memory: chamadas por ferramenta, cliente e dia, notas mais lidas, "
        "buscas por modo e notas nunca lidas no período. Lê o log de uso (sem conteúdo de nota)."
    ),
    tags={"diagnostics"},
    annotations={"title": "Usage Stats", "readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
    output_schema=None,
)
def usage_stats(days: int = 30, top: int = 15) -> str:
    """Resumo de uso dos últimos `days` dias; `top` limita as listas."""
    since = datetime.now(timezone.utc) - timedelta(days=max(1, days))
    rows = []
    for path, tag in _sources():
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
                row["tool"] = _tool_name(str(row.get("tool", "")))
                if row["tool"] == "usage_stats" or row.get("client") in _IGNORED_CLIENTS:
                    continue
                if datetime.fromisoformat(row["ts"]) >= since:
                    row["client"] = tag + (row.get("client") or "desconhecido")
                    rows.append(row)
            except Exception:
                continue
    if not rows:
        return f"Nenhuma chamada registrada nos últimos {days} dias."
    rows.sort(key=lambda r: r["ts"])

    by_tool = Counter(r["tool"] for r in rows)
    by_client = Counter(r["client"] for r in rows)
    by_day = Counter(r["ts"][:10] for r in rows)
    errors = sum(1 for r in rows if not r.get("ok", True))
    reads = Counter(_slug(r["identifier"].split("/")[-1]) for r in rows if r["tool"] in _READ_TOOLS and r.get("identifier"))
    modes = Counter(r.get("search_type") or "padrão" for r in rows if r["tool"].startswith("search"))
    n_read = sum(v for t, v in by_tool.items() if t in _READ_TOOLS)
    n_search = sum(v for t, v in by_tool.items() if t in _SEARCH_TOOLS)
    n_write = sum(v for t, v in by_tool.items() if t in _WRITE_TOOLS)

    out = [f"# Uso do Basic Memory (últimos {days} dias, desde {rows[0]['ts'][:10]})", ""]
    out.append(f"Chamadas: {len(rows)} (leitura {n_read}, busca {n_search}, escrita {n_write}); erros: {errors}.")
    out += ["", "## Por cliente"] + [f"- {c}: {n}" for c, n in by_client.most_common(top)]
    out += ["", "## Por ferramenta"] + [f"- {t}: {n}" for t, n in by_tool.most_common(top)]
    out += ["", "## Por dia"] + [f"- {d}: {n}" for d, n in sorted(by_day.items())[-14:]]
    if modes:
        out += ["", "## Buscas por modo"] + [f"- {m}: {n}" for m, n in modes.most_common()]
    if reads:
        out += ["", "## Notas mais lidas"] + [f"- {n}x {s}" for s, n in reads.most_common(top)]

    unread = []
    for name, root in _roots():
        if not root.is_dir():
            continue
        for p in root.rglob("*.md"):
            if ".git" in p.parts or p.name == "index.md":
                continue
            if _slug(p.stem) not in reads:
                unread.append(f"{name}/{p.relative_to(root).as_posix()}")
    out += ["", f"## Notas nunca lidas no período ({len(unread)})"] + [f"- {u}" for u in sorted(unread)[:200]]
    return "\n".join(out)
