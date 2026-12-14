$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
$null = [Windows.Storage.StorageFile,Windows.Foundation,ContentType=WindowsRuntime]

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'})[0]
function Await($WinRtTask, $ResultType) {
  $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
  $netTask = $asTask.Invoke($null, @($WinRtTask))
  $netTask.Wait(-1) | Out-Null
  $netTask.Result
}

$path = (Resolve-Path "print_lodi_image.png").Path
$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])

$engine = $null
foreach ($lang in @("pt-BR","pt","en-US")) {
  try {
    $l = New-Object Windows.Globalization.Language $lang
    $e = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($l)
    if ($e -ne $null) { $engine = $e; Write-Output ("LANG=" + $lang); break }
  } catch {}
}
if ($engine -eq $null) { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages(); Write-Output "LANG=userprofile" }
if ($engine -eq $null) { Write-Output "NO_ENGINE"; exit 1 }

$result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
Write-Output "-----LINES-----"
foreach ($line in $result.Lines) {
  $w = @($line.Words)
  if ($w.Count -eq 0) { continue }
  $a = $w[0].BoundingRect
  $b = $w[$w.Count-1].BoundingRect
  $x = [int][double]$a.X; $y = [int][double]$a.Y
  $x2 = [int]([double]$b.X + [double]$b.Width)
  $h = [int][double]$a.Height
  Write-Output ("[{0},{1},{2},{3}] {4}" -f $x,$y,$x2,$h,$line.Text)
}
