# memory

[Basic Memory](https://github.com/basicmachines-co/basic-memory) em dois lugares, com o mesmo código: um servidor
(Docker, atrás de um portal MCP) e um PC (Windows). As notas são Markdown num repositório git próprio; cada lado
tem o seu índice e sincroniza as notas com esse repositório a cada 5 minutos.

```
Basic Memory no servidor ── notas ──┐
                                    ├── repositório git das notas (privado)
Basic Memory no PC ──────── notas ──┘
```

- **Mesmo código:** `patches/apply.py` roda na imagem Docker (`docker/Dockerfile`) e na instalação do PC
  (`local/install.ps1`). Tudo que muda entre os lados vem do ambiente (`.env.example`).
- **Mesmas dependências:** `constraints.txt` fixa a versão de cada pacote. O PC instala com ele; na imagem,
  `patches/pin_deps.py` ajusta o que veio na imagem oficial para as mesmas versões.
- **Vetores:** cada lado indexa por conta própria, então o PC pode usar um modelo maior que o servidor.
- **Sincronização:** `sync/memory-sync.sh` faz commit, junta com o remoto e envia. Conflito na mesma nota guarda a
  versão deste lado como cópia `(conflito ...)` ao lado; nada se perde.
- **Uso:** cada lado grava o próprio log (`BASIC_MEMORY_USAGE_LOG`); a ferramenta `usage_stats` junta os logs
  listados em `BASIC_MEMORY_USAGE_EXTRA`.

## Patches (`patches/apply.py`)

1. Nomes de arquivo válidos como página do [SilverBullet](https://silverbullet.md).
2. Log de uso por chamada (sem conteúdo de nota) e a ferramenta `usage_stats`.
3. Prefixo opcional nas ferramentas (`BASIC_MEMORY_TOOL_PREFIX`), para o servidor local ter os mesmos nomes que um
   portal que já prefixa (`memory_read_note`).

Cada patch falha alto se o upstream mudar o trecho que ele altera.

## Servidor

1. Imagem: `docker/Dockerfile` com `MEMORY_REF` no commit deste repositório.
2. Notas: clone do repositório das notas no volume de dados.
3. Sincronização: copie `sync/` para `/opt/memory/sync`, `sync/memory-sync.service` para `/etc/systemd/system/` e crie
   `/etc/memory-sync.env` com `MEMORY_NOTES_DIR`, `MEMORY_SYNC_SIDE`, `MEMORY_SYNC_OWNER` e `MEMORY_SYNC_INTERVAL`.

## PC (Windows)

Requisitos: [uv](https://docs.astral.sh/uv/), Git for Windows e o clone do repositório das notas.

```powershell
copy .env.example .env   # ajuste os caminhos
pwsh local/install.ps1   # instala, aplica os patches e registra as tarefas agendadas
basic-memory reindex     # primeira indexação (vetores)
```
