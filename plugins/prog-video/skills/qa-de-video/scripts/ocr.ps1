# OCR de privacidade (Windows.Media.Ocr, já vem no Windows 10/11): lê o texto de cada quadro e procura dados reais.
# Uso: powershell -ExecutionPolicy Bypass -File qa\ocr.ps1 -Pasta qa\_ocr -Saida qa\ocr_v2.txt [-Termos 'Nome','Empresa','@']
# -Termos: palavras que não podem aparecer no vídeo (nomes reais, e-mails, marcas de clientes).
param([string]$Pasta, [string]$Saida, [string[]]$Termos = @('@', '.com', '.com.br', 'gmail'))
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Esperar($op, [type]$tipo) { $t = $asTask.MakeGenericMethod($tipo).Invoke($null, @($op)); $t.Wait(-1) | Out-Null; $t.Result }
$motor = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('pt-BR'))
if (-not $motor) { $motor = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('en-US')) }  # sem o pacote pt-BR, o en-US serve para o alfabeto latino (acento pode sair errado)
$proibidos = $Termos
$linhas = @()
$achados = @()
foreach ($arq in Get-ChildItem $Pasta -Filter *.png | Sort-Object Name) {
  $f = Esperar ([Windows.Storage.StorageFile]::GetFileFromPathAsync($arq.FullName)) ([Windows.Storage.StorageFile])
  $s = Esperar ($f.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
  $dec = Esperar ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($s)) ([Windows.Graphics.Imaging.BitmapDecoder])
  $bmp = Esperar ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
  $r = Esperar ($motor.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
  $s.Dispose()
  $txt = ($r.Lines | ForEach-Object { $_.Text }) -join ' | '
  $linhas += "$($arq.BaseName): $txt"
  foreach ($p in $proibidos) {
    $rx = if ($p -match '^\w+$') { "\b$([regex]::Escape($p))\b" } else { [regex]::Escape($p) }
    if ($txt -cmatch $rx) { $achados += "$($arq.BaseName): '$p' em: $txt" }
  }
}
$linhas | Set-Content $Saida -Encoding utf8
"--- termos proibidos encontrados: $($achados.Count)"
$achados
