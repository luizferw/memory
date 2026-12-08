"""Espera o servidor local responder (até 2 min) e faz uma busca de cada tipo, para carregar o modelo de vetores."""
import asyncio
import sys

import mcp.types as mt
from fastmcp import Client

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8770/mcp"
# Nome de cliente que o usage_stats ignora: aquecimento não é uso.
INFO = mt.Implementation(name="memory-warmup", version="1")


async def main() -> None:
    for _ in range(60):
        try:
            async with Client(URL, client_info=INFO) as c:
                tools = {t.name for t in await c.list_tools()}
                name = "memory_search_notes" if "memory_search_notes" in tools else "search_notes"
                for mode in ("vector", "text"):
                    await c.call_tool(name, {"query": "aquecimento", "search_type": mode, "page_size": 1})
                return
        except Exception:
            await asyncio.sleep(2)


asyncio.run(main())
