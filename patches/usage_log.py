"""Registro de uso das ferramentas MCP (JSONL). Nunca grava conteúdo de nota."""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import mcp.types as mt
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext

USAGE_FILE = Path(os.environ.get("BASIC_MEMORY_USAGE_LOG", "/app/data/usage.jsonl"))
_ARG_KEYS = ("identifier", "title", "query", "dir_name", "directory", "project", "search_type")


def _clip(value: Any, limit: int = 120) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return text[:limit]


def _client_name(context: MiddlewareContext) -> str | None:
    try:
        from basic_memory.mcp.client_info import client_info_from_context

        fastmcp_context = context.fastmcp_context
        info = client_info_from_context(fastmcp_context) if fastmcp_context is not None else None
        return (info or {}).get("name")
    except Exception:
        return None


def record(entry: dict) -> None:
    # O log nunca pode derrubar uma chamada de ferramenta.
    try:
        USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with USAGE_FILE.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        pass


class UsageLogMiddleware(Middleware):
    async def on_call_tool(
        self,
        context: MiddlewareContext[mt.CallToolRequestParams],
        call_next: CallNext[mt.CallToolRequestParams, Any],
    ) -> Any:
        started = time.monotonic()
        ok = True
        try:
            return await call_next(context)
        except Exception:
            ok = False
            raise
        finally:
            try:
                message = context.message
                arguments = message.arguments or {}
                entry: dict[str, Any] = {
                    "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "tool": message.name,
                    "ok": ok,
                    "ms": int((time.monotonic() - started) * 1000),
                    "client": _client_name(context),
                }
                for key in _ARG_KEYS:
                    value = arguments.get(key)
                    if value not in (None, "", [], {}):
                        entry[key] = _clip(value)
                record(entry)
            except Exception:
                pass
