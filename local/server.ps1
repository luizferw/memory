# Servidor local do Basic Memory (streamable HTTP em 127.0.0.1:$MEMORY_PORT/mcp), com a configuração do .env.
# Roda oculto pela tarefa agendada "memory - servidor" (criada por install.ps1).
. (Join-Path $PSScriptRoot 'env.ps1')
$data = Need 'MEMORY_DATA_DIR'
New-Item -ItemType Directory -Force $data | Out-Null
$env:PYTHONUTF8 = '1'
$port = if ($env:MEMORY_PORT) { $env:MEMORY_PORT } else { '8770' }
$bm = Join-Path $env:USERPROFILE '.local\bin\basic-memory.exe'
$py = Join-Path (& uv tool dir) 'basic-memory\Scripts\python.exe'
$log = Join-Path $data 'server.log'
# Se o servidor sair, religa na hora e anota quando e com que código (a tarefa agendada só religaria em até 5 min).
while ($true) {
  # A primeira busca vector carrega o modelo (alguns segundos): aquece em paralelo assim que o servidor responder.
  Start-Process -WindowStyle Hidden -FilePath $py -ArgumentList @((Join-Path $PSScriptRoot 'warmup.py'), "http://127.0.0.1:$port/mcp")
  & $bm mcp --transport streamable-http --host 127.0.0.1 --port $port --path /mcp *>> $log
  Add-Content -Path $log -Value "### servidor saiu em $(Get-Date -Format s) com código $LASTEXITCODE; religando" -Encoding utf8
  Start-Sleep -Seconds 3
}
