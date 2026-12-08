# Instala (ou reinstala) o Basic Memory local no Windows com os mesmos patches do servidor e registra as tarefas
# agendadas "memory - servidor" e "memory - sincroniza" (no logon e religadas a cada 5 min se caírem), sem janela.
# Uso: pwsh local/install.ps1 [-TasksOnly]   (precisa de uv, Git for Windows e do .env na raiz do repositório)
param([switch]$TasksOnly)
. (Join-Path $PSScriptRoot 'env.ps1')
$root = Split-Path $PSScriptRoot -Parent

if (-not $TasksOnly) {
  $version = if ($env:BASIC_MEMORY_VERSION) { $env:BASIC_MEMORY_VERSION } else { '0.23.2' }
  # --link-mode copy: sem ele o uv liga os arquivos ao cache por hardlink e os patches alterariam o próprio cache.
  # --reinstall traz o pacote limpo antes de aplicar os patches.
  # -c constraints.txt: as mesmas versões de dependências do servidor (patches/pin_deps.py faz o mesmo na imagem).
  uv tool install "basic-memory==$version" --python 3.12 --reinstall --link-mode copy -c (Join-Path $root 'constraints.txt') | Out-Null
  $py = Join-Path (& uv tool dir) 'basic-memory\Scripts\python.exe'
  & $py -X utf8 (Join-Path $root 'patches\apply.py')
  if ($LASTEXITCODE) { throw 'apply.py falhou: revise os patches para esta versão do Basic Memory' }
}

# conhost --headless: console sem janela, herdado pelos filhos (git bash, wsl, python). Só com -WindowStyle Hidden
# o powershell ainda pisca uma janela a cada vez que a tarefa sobe.
$ps = 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
  -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
foreach ($t in @(@{ Name = 'memory - servidor'; File = 'server.ps1' }, @{ Name = 'memory - sincroniza'; File = 'sync.ps1' })) {
  $action = New-ScheduledTaskAction -Execute 'C:\Windows\System32\conhost.exe' `
    -Argument "--headless `"$ps`" -NoProfile -ExecutionPolicy Bypass -File `"$(Join-Path $PSScriptRoot $t.File)`""
  $triggers = @(
    (New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME),
    (New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5))
  )
  Register-ScheduledTask -TaskName $t.Name -Action $action -Trigger $triggers -Settings $settings -Force | Out-Null
  Write-Host "tarefa '$($t.Name)' registrada"
}
