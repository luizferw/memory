# Sincroniza as notas locais com o repositório git a cada MEMORY_SYNC_INTERVAL segundos (padrão 300) e, se
# MEMORY_USAGE_PULL_CMD estiver definido, roda esse comando no mesmo ritmo (ex.: copiar o log de uso do servidor para
# BASIC_MEMORY_USAGE_EXTRA). Roda oculto pela tarefa agendada "memory - sincroniza" (criada por install.ps1).
. (Join-Path $PSScriptRoot 'env.ps1')
$notes = (Need 'MEMORY_NOTES_DIR') -replace '\\', '/'
$side = if ($env:MEMORY_SYNC_SIDE) { $env:MEMORY_SYNC_SIDE } else { $env:COMPUTERNAME.ToLower() }
$interval = if ($env:MEMORY_SYNC_INTERVAL) { [int]$env:MEMORY_SYNC_INTERVAL } else { 300 }
$bash = if ($env:MEMORY_GIT_BASH) { $env:MEMORY_GIT_BASH } else { 'C:\Program Files\Git\bin\bash.exe' }
$script = (Join-Path (Split-Path $PSScriptRoot -Parent) 'sync\memory-sync.sh') -replace '\\', '/'
$log = Join-Path (Need 'MEMORY_DATA_DIR') 'sync.log'
while ($true) {
  $r = (& $bash $script $notes $side 2>&1 | Select-Object -Last 1) -as [string]
  if ($r -notlike 'ok*') { Add-Content -Path $log -Value "$(Get-Date -Format s) $r" -Encoding utf8 }
  if ($env:MEMORY_USAGE_PULL_CMD) { cmd.exe /c $env:MEMORY_USAGE_PULL_CMD 2>&1 | Out-Null }
  Start-Sleep -Seconds $interval
}
