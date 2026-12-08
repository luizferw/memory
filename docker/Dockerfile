# Basic Memory do servidor (VPS) com os patches deste repositório, numa versão fixa por commit.
# O mesmo apply.py roda no PC (local/install.ps1): servidor e PC ficam com o mesmo código.
# Para atualizar: troque MEMORY_REF pelo commit novo deste repositório (e BASIC_MEMORY_VERSION, se for o caso).
ARG BASIC_MEMORY_VERSION=0.23.2
FROM ghcr.io/basicmachines-co/basic-memory:${BASIC_MEMORY_VERSION}
ARG MEMORY_REPO=luizferw/memory
ARG MEMORY_REF=main
USER root
RUN mkdir -p /home/appuser/.basic-memory /app/data/basic-memory && chown -R appuser /home/appuser/.basic-memory /app/data
RUN python -c "import io,tarfile,urllib.request; u='https://codeload.github.com/${MEMORY_REPO}/tar.gz/${MEMORY_REF}'; tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(u).read())).extractall('/opt', filter='data')" \
 && python /opt/memory-*/patches/pin_deps.py /opt/memory-*/constraints.txt \
 && python /opt/memory-*/patches/apply.py && rm -rf /opt/memory-*
USER appuser
ENV BASIC_MEMORY_DEFAULT_PROJECT=main BASIC_MEMORY_SYNC_CHANGES=true BASIC_MEMORY_LOG_LEVEL=INFO
CMD ["basic-memory", "mcp", "--transport", "streamable-http", "--host", "0.0.0.0", "--port", "8000", "--path", "/mcp"]
