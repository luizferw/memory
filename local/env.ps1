# Carrega o .env da raiz do repositório no ambiente do processo (KEY=VALUE por linha; # comenta; sem aspas).
$envFile = Join-Path (Split-Path $PSScriptRoot -Parent) '.env'
if (-not (Test-Path $envFile)) { throw "Falta $envFile (copie .env.example e ajuste)" }
foreach ($line in Get-Content $envFile -Encoding utf8) {
  if ($line -match '^\s*(#|$)') { continue }
  $k, $v = $line -split '=', 2
  [Environment]::SetEnvironmentVariable($k.Trim(), $v, 'Process')
}
function Need($name) { $v = [Environment]::GetEnvironmentVariable($name); if (-not $v) { throw "Defina $name no .env" }; $v }
