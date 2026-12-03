# Prepara o computador (Windows 10/11) para o plugin Prog Video, sem precisar saber nada técnico.
#
# O que faz, nesta ordem (pula o que já estiver certo):
#   1. FFmpeg "full build" (cortes, cor, estabilização, loudness)   winget Gyan.FFmpeg
#   2. Node.js 20+ (Remotion, a montagem do vídeo)                   winget OpenJS.NodeJS.LTS
#   3. Python 3.10 a 3.13 (scripts de análise e mixagem)             winget Python.Python.3.12
#   4. Ambiente isolado do Python (venv) com as bibliotecas de análise, transcrição e áudio;
#      se houver placa NVIDIA, também as bibliotecas que deixam a transcrição rápida.
#   5. Confere tudo e mostra um resumo.
#
# Uso:
#   powershell -NoProfile -ExecutionPolicy Bypass -File preparar-ambiente.ps1
#   ... -SoConferir      só mostra o que falta, sem instalar nada
#   ... -ComSom          instala também o earshot (crítica de áudio por IA, ~1,1 GB de modelos)
#   ... -Venv <pasta>    outro lugar para o venv (padrão: %LOCALAPPDATA%\venvs\whisper, o que as skills usam)
#
# Pode rodar quantas vezes quiser: o que já está instalado não é instalado de novo.

param(
    [switch]$SoConferir,
    [switch]$ComSom,
    [string]$Venv = (Join-Path $env:LOCALAPPDATA 'venvs\whisper')
)

$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$resumo = [System.Collections.Generic.List[object]]::new()

function Escrever-Passo($texto) { Write-Host ''; Write-Host "==> $texto" -ForegroundColor Cyan }
function Anotar($item, $ok, $detalhe) { $resumo.Add([pscustomobject]@{ Item = $item; Ok = $ok; Detalhe = $detalhe }) }

function Atualizar-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
                [Environment]::GetEnvironmentVariable('Path', 'User')
}

function Instalar-Winget($id, $nome, [string[]]$extra = @()) {
    if ($SoConferir) { return $false }
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Host "   O winget (instalador do Windows) não foi encontrado. Instale o 'Instalador de Aplicativo' pela Microsoft Store e rode de novo." -ForegroundColor Yellow
        return $false
    }
    Write-Host "   Instalando $nome... (se o Windows pedir permissão, clique em Sim)"
    $argumentos = @('install', '--id', $id, '-e', '--silent', '--accept-source-agreements', '--accept-package-agreements') + $extra
    & winget @argumentos | Out-Host
    Atualizar-Path
    return $true
}

# ---------------------------------------------------------------- 1. FFmpeg
Escrever-Passo 'FFmpeg'
function Conferir-FFmpeg {
    if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { return 'ausente' }
    $filtros = (& ffmpeg -hide_banner -filters 2>$null) -join "`n"
    foreach ($f in 'vidstabdetect', 'loudnorm', 'ebur128', 'xfade') {
        if ($filtros -notmatch "\b$f\b") { return "sem $f" }
    }
    return 'ok'
}
$ff = Conferir-FFmpeg
if ($ff -ne 'ok') {
    Write-Host "   FFmpeg: $ff."
    if (Instalar-Winget 'Gyan.FFmpeg' 'o FFmpeg completo') { $ff = Conferir-FFmpeg }
}
if ($ff -eq 'ok') {
    $versao = ((& ffmpeg -hide_banner -version 2>$null) | Select-Object -First 1) -replace '^ffmpeg version (\S+).*', '$1'
    Write-Host "   OK ($versao, com estabilização e loudness)" -ForegroundColor Green
    Anotar 'FFmpeg' $true $versao
} else {
    Write-Host "   Falta: FFmpeg completo ($ff)." -ForegroundColor Yellow
    Anotar 'FFmpeg' $false "$ff (winget install Gyan.FFmpeg)"
}

# ---------------------------------------------------------------- 2. Node.js
Escrever-Passo 'Node.js'
function Versao-Node {
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) { return 0 }
    $v = (& node -v 2>$null) -replace '^v', ''
    try { return [int]($v.Split('.')[0]) } catch { return 0 }
}
$node = Versao-Node
if ($node -lt 20) {
    Write-Host "   Node.js: $(if ($node) { "versão $node, precisa da 20 ou mais nova" } else { 'ausente' })."
    if (Instalar-Winget 'OpenJS.NodeJS.LTS' 'o Node.js') { $node = Versao-Node }
}
if ($node -ge 20) {
    Write-Host "   OK ($(& node -v))" -ForegroundColor Green
    Anotar 'Node.js' $true (& node -v)
} else {
    Write-Host '   Falta: Node.js 20 ou mais novo.' -ForegroundColor Yellow
    Anotar 'Node.js' $false 'winget install OpenJS.NodeJS.LTS'
}

# ---------------------------------------------------------------- 3. Python
Escrever-Passo 'Python'
# Devolve o comando de um Python 3.10 a 3.13 que funciona de verdade.
# O "python" da Microsoft Store (atalho vazio) não conta.
function Achar-Python {
    $candidatos = @(@('py', '-3.12'), @('py', '-3.13'), @('py', '-3.11'), @('py', '-3.10'), @('python'), @('python3'))
    foreach ($c in $candidatos) {
        if (-not (Get-Command $c[0] -ErrorAction SilentlyContinue)) { continue }
        $resto = @($c | Select-Object -Skip 1)
        # Sem aspas duplas no código: o PowerShell 5.1 as apaga ao chamar programas.
        $v = & $c[0] @resto -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($LASTEXITCODE -eq 0 -and $v -match '^3\.(1[0-3])$') { return , $c }
    }
    return $null
}
$py = Achar-Python
if (-not $py) {
    Write-Host '   Python 3.10 a 3.13: ausente.'
    if (Instalar-Winget 'Python.Python.3.12' 'o Python 3.12' @('--scope', 'user')) { $py = Achar-Python }
}
if ($py) {
    $pyResto = @($py | Select-Object -Skip 1)
    $pyVersao = & $py[0] @pyResto -c 'import sys; print(sys.version.split()[0])'
    Write-Host "   OK (Python $pyVersao)" -ForegroundColor Green
    Anotar 'Python' $true $pyVersao
} else {
    Write-Host '   Falta: Python 3.12.' -ForegroundColor Yellow
    Anotar 'Python' $false 'winget install Python.Python.3.12'
}

# ---------------------------------------------------------------- 4. venv com as bibliotecas
Escrever-Passo "Bibliotecas do Python (venv em $Venv)"
$temNvidia = $false
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    $gpu = @(& nvidia-smi --query-gpu=name --format=csv,noheader 2>$null)[0]
    if ($gpu -and $gpu -notmatch 'fail|error|not found') { $temNvidia = $true; Write-Host "   Placa de vídeo NVIDIA: $gpu (transcrição rápida)" }
}
if (-not $temNvidia) { Write-Host '   Sem placa NVIDIA: a transcrição funciona pela CPU, só que mais devagar.' }

$pacotes = @('faster-whisper', 'scenedetect', 'opencv-python-headless', 'pyloudnorm', 'soundfile', 'pedalboard', 'librosa', 'pillow')
if ($temNvidia) { $pacotes += @('nvidia-cublas-cu12', 'nvidia-cudnn-cu12>=9,<10') }
$modulos = 'faster_whisper, scenedetect, cv2, pyloudnorm, soundfile, pedalboard, librosa, PIL'
$vpy = Join-Path $Venv 'Scripts\python.exe'

function Conferir-Venv {
    if (-not (Test-Path $vpy)) { return $false }
    & $vpy -c "import $modulos" 2>$null
    return ($LASTEXITCODE -eq 0)
}

$venvOk = Conferir-Venv
if (-not $venvOk -and -not $SoConferir -and $py) {
    if (-not (Test-Path $vpy)) {
        Write-Host '   Criando o ambiente isolado...'
        New-Item -ItemType Directory -Force (Split-Path $Venv) | Out-Null
        & $py[0] @pyResto -m venv $Venv
    }
    Write-Host '   Instalando as bibliotecas (alguns minutos; ~0,7 GB, ou ~2,7 GB com placa NVIDIA)...'
    & $vpy -m pip install --upgrade pip --quiet --disable-pip-version-check
    & $vpy -m pip install @pacotes --disable-pip-version-check | Out-Host
    $venvOk = Conferir-Venv
}
if ($venvOk) {
    Write-Host '   OK (análise, transcrição e áudio)' -ForegroundColor Green
    Anotar 'Bibliotecas do Python' $true $Venv
} else {
    Write-Host '   Falta: bibliotecas do Python no venv.' -ForegroundColor Yellow
    Anotar 'Bibliotecas do Python' $false "$Venv (rode este script sem -SoConferir)"
}

# ---------------------------------------------------------------- 5. Opcional: earshot
if ($ComSom -and -not $SoConferir) {
    Escrever-Passo 'earshot (crítica de áudio por IA)'
    $som = Join-Path $PSScriptRoot '..\skills\audio-para-video\scripts\instalar-ferramentas-de-som.ps1'
    & powershell -NoProfile -ExecutionPolicy Bypass -File $som
    Anotar 'earshot (opcional)' ($LASTEXITCODE -eq 0) 'crítica de áudio'
}

# ---------------------------------------------------------------- Resumo
Write-Host ''
Write-Host '================ Resumo ================' -ForegroundColor Cyan
foreach ($r in $resumo) {
    $marca = if ($r.Ok) { '[ok]   ' } else { '[falta]' }
    $cor = if ($r.Ok) { 'Green' } else { 'Yellow' }
    Write-Host ("{0} {1,-24} {2}" -f $marca, $r.Item, $r.Detalhe) -ForegroundColor $cor
}
$faltando = @($resumo | Where-Object { -not $_.Ok }).Count
Write-Host ''
if ($faltando -eq 0) {
    Write-Host 'Tudo pronto. O modelo de transcrição (~3 GB) baixa sozinho na primeira transcrição, e o Remotion se instala no primeiro vídeo.' -ForegroundColor Green
    exit 0
} else {
    Write-Host "Faltam $faltando item(ns). Se acabou de instalar algo, feche e abra o terminal (ou o Claude Code) e rode de novo." -ForegroundColor Yellow
    exit 1
}
