# Instala as ferramentas de som usadas pela skill audio-para-video (Windows).
# Este script faz:
#   - o programa earshot (uv tool, versão fixa v0.4.1, repositório oficial github.com/Leonxlnx/earshot, MIT);
#   - o registro do servidor MCP "earshot" no Claude Code (fica no .claude.json, que o backup não copia);
#   - os modelos de áudio (~1,1 GB, baixados pelo "earshot doctor --load").
# Uso: powershell -NoProfile -ExecutionPolicy Bypass -File instalar-ferramentas-de-som.ps1
# Pré-requisitos: ffmpeg e Python 3.12 (winget install Gyan.FFmpeg / Python.Python.3.12), Claude Code logado.

$ErrorActionPreference = 'Stop'
$versao = 'v0.4.1'

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host 'Instalando o uv (gerenciador de ferramentas Python)...'
    winget install --id astral-sh.uv -e --accept-source-agreements --accept-package-agreements
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'User') + ';' + [Environment]::GetEnvironmentVariable('Path', 'Machine')
}

Write-Host "Instalando o earshot $versao..."
uv tool install --force "earshot[mcp] @ git+https://github.com/Leonxlnx/earshot@$versao"

$exe = Join-Path $env:USERPROFILE '.local\bin\earshot.exe'
if (-not (Test-Path $exe)) { throw "earshot.exe não apareceu em $exe" }

Write-Host 'Baixando e testando os modelos (pode levar alguns minutos)...'
& $exe doctor --load

Write-Host 'Registrando o servidor MCP no Claude Code (escopo do usuário)...'
claude mcp remove earshot --scope user 2>$null
claude mcp add earshot --scope user -e EARSHOT_THREADS=3 -- $exe mcp

Write-Host 'Pronto. Abra uma sessão nova do Claude Code e rode /mcp: o earshot deve aparecer conectado.'
