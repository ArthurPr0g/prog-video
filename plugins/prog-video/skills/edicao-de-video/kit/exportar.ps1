# Fase 9 - pipeline completo de exportação (reproduzível).
# Uso (na pasta do projeto):  powershell -File project\exportar.ps1 [-Musica <id>] [-Versao v1]
# Lê o nome do vídeo de planning\projeto.json  ->  {"nome": "Meu Video - Reels"}
param([string]$Musica = "", [string]$Versao = "v1")
$ErrorActionPreference = "Stop"
$py = "$env:LOCALAPPDATA\venvs\whisper\Scripts\python.exe"   # venv de análise (ver README do kit)
$nome = "Video"
if (Test-Path planning\projeto.json) { $nome = (Get-Content planning\projeto.json -Raw -Encoding utf8 | ConvertFrom-Json).nome }

python -I project\montar_timeline.py $Musica
Push-Location project\remotion
# nome com a versão: um player aberto travando o arquivo antigo não derruba o render (EBUSY no rename)
npx remotion render src/index.ts Reels "..\..\exports\render\video_sem_audio_$Versao.mp4" --codec=h264 --crf=14 --muted --concurrency=8
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "render do Remotion falhou" }
Pop-Location
& $py project\mixar.py

# Remotion entrega yuvj420p/BT.601 full range: converte para BT.709 limitado (padrão de vídeo)
$vf = "scale=in_range=full:out_range=limited:in_color_matrix=bt601:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p"
foreach ($par in @(@("mix_com_musica", "$nome $Versao.mp4"), @("mix_sem_musica", "$nome $Versao (sem trilha).mp4"))) {
  ffmpeg -v error -y -i "exports\render\video_sem_audio_$Versao.mp4" -i "exports\render\$($par[0]).wav" -map 0:v -map 1:a `
    -vf $vf -c:v libx264 -preset slow -crf 16 -profile:v high -level 4.2 -r 30 -maxrate 20M -bufsize 40M `
    -x264-params "colorprim=bt709:transfer=bt709:colormatrix=bt709:range=tv" -color_range tv -colorspace bt709 `
    -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart "exports\$($par[1])"
}
& $py project\verificar_mix.py
Write-Host "ok: exports\$nome $Versao.mp4"
