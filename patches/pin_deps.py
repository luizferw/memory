"""Alinha as dependências já instaladas no ambiente atual com constraints.txt (as mesmas versões do PC).

Uso: python pin_deps.py <constraints.txt>     (na imagem Docker, antes do apply.py)

Só troca a versão de pacotes que já estão instalados e cuja versão difere; não instala pacotes novos (assim o que só
existe no Windows, como pywin32, fica de fora). Usa o uv se houver; senão, o pip do próprio Python.
"""

import importlib.metadata as md
import re
import shutil
import subprocess
import sys

pins = {}
for line in open(sys.argv[1], encoding="utf-8"):
    m = re.match(r"^([A-Za-z0-9_.\-]+)==([^\s;]+)", line.strip())
    if m:
        pins[re.sub(r"[-_.]+", "-", m.group(1)).lower()] = m.group(2)

changes = []
for dist in md.distributions():
    name = re.sub(r"[-_.]+", "-", dist.metadata["Name"]).lower()
    if name in pins and dist.version != pins[name] and name != "basic-memory":
        changes.append(f"{name}=={pins[name]}")

if not changes:
    print("dependências já alinhadas")
    sys.exit(0)
print(f"alinhando {len(changes)} pacotes: {' '.join(changes)}")
uv = shutil.which("uv")
cmd = [uv, "pip", "install", "--python", sys.executable, *changes] if uv else [sys.executable, "-m", "pip", "install", *changes]
subprocess.run(cmd, check=True)
