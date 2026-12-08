"""Aplica os patches ao Basic Memory instalado (na imagem Docker ou num `uv tool` local).

Uso: python apply.py            (acha o pacote basic_memory pelo próprio Python que o roda)

Patches, todos idempotentes, e cada um falha alto se o upstream mudar a âncora (assim uma troca de versão não perde
um patch em silêncio):
1. Nomes de arquivo válidos como página do SilverBullet ($ # @ ^ [ ] { } fora, ".ext" final vira "-ext").
2. Log de uso por chamada de ferramenta (usage_log.py) e a ferramenta usage_stats (usage_stats.py).
3. Prefixo opcional nos nomes das ferramentas (BASIC_MEMORY_TOOL_PREFIX=memory -> memory_read_note), para um servidor
   local ter os mesmos nomes que um portal que já prefixa.
"""

import pathlib
import shutil

import basic_memory

BM = pathlib.Path(basic_memory.__file__).parent
HERE = pathlib.Path(__file__).parent
U = dict(encoding="utf-8")


def patch_filenames() -> None:
    fu = BM / "file_utils.py"
    s = fu.read_text(**U)
    if "# silverbullet-safe-names" in s:
        return
    anchor = '    text = re.sub(r\'[<>:"|?*]\', replacement, text)\n'
    assert anchor in s, "sanitize_for_filename mudou no upstream; revisar o patch de nomes"
    extra = (
        anchor
        + "    # silverbullet-safe-names: $ # @ ^ are link syntax there (anchor, header, position, meta)\n"
        + '    text = re.sub(r"[$#@^\\[\\]{}]", "", text)\n'
        + '    text = re.sub(r"\\s{2,}", " ", text).strip()\n'
        + '    text = text.lstrip(".^ ")\n'
        + '    text = re.sub(r"\\.([A-Za-z0-9]+)$", r"-\\1", text)\n'
    )
    fu.write_text(s.replace(anchor, extra, 1), **U)


def patch_usage_and_prefix() -> None:
    shutil.copy(HERE / "usage_log.py", BM / "mcp" / "usage_log.py")
    shutil.copy(HERE / "usage_stats.py", BM / "mcp" / "tools" / "usage_stats.py")

    server = BM / "mcp" / "server.py"
    s = server.read_text(**U)
    anchor = "mcp.add_middleware(MCPClientInfoMiddleware())\n"
    if "# usage-log" not in s:
        assert anchor in s, "server.py mudou no upstream; revisar o patch de usage-log"
        s = s.replace(
            anchor,
            anchor + "from basic_memory.mcp.usage_log import UsageLogMiddleware  # usage-log\nmcp.add_middleware(UsageLogMiddleware())\n",
            1,
        )
    if "# tool-prefix" not in s:
        s += (
            "\nimport os as _os  # tool-prefix\n"
            "if _os.environ.get('BASIC_MEMORY_TOOL_PREFIX'):  # tool-prefix\n"
            "    from fastmcp.server.transforms.namespace import Namespace  # tool-prefix\n"
            "    mcp.add_transform(Namespace(_os.environ['BASIC_MEMORY_TOOL_PREFIX']))  # tool-prefix\n"
        )
    server.write_text(s, **U)

    init = BM / "mcp" / "tools" / "__init__.py"
    t = init.read_text(**U)
    if "usage_stats" not in t:
        anchor = "from basic_memory.mcp.tools.basic_memory_diagnostics import basic_memory_diagnostics\n"
        assert anchor in t, "tools/__init__.py mudou no upstream; revisar o patch de usage-log"
        t = t.replace(anchor, anchor + "from basic_memory.mcp.tools.usage_stats import usage_stats  # usage-log\n", 1)
        assert "__all__ = [\n" in t, "__all__ não encontrado em tools/__init__.py"
        t = t.replace("__all__ = [\n", '__all__ = [\n    "usage_stats",\n', 1)
        init.write_text(t, **U)


if __name__ == "__main__":
    patch_filenames()
    patch_usage_and_prefix()
    print(f"patches aplicados em {BM}")
