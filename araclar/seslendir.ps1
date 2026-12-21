<#
.SYNOPSIS
  Türkçe metni WAV dosyalarına seslendirir (Windows'un Tolga sesiyle).

.DESCRIPTION
  NEDEN BU KADAR DOLAMBAÇLI. Windows'un Türkçe sesi (Tolga) "OneCore"
  tarafında kayıtlı. PowerShell'in alışıldık `System.Speech` arayüzü
  yalnızca eski SAPI5 kayıtlarını görüyor; orada Türkçe yok. Sesi
  görebilen arayüz WinRT'deki Windows.Media.SpeechSynthesis.

  Bu betik girdi olarak bir JSON dosyası alır: [{"ad": "...",
  "metin": "..."}, ...] ve her öğe için <ad>.wav üretir.

.PARAMETER Girdi
  JSON dosyasının yolu.

.PARAMETER Klasor
  WAV'ların yazılacağı klasör.

.PARAMETER Ses
  Ses adının içinde geçmesi gereken dizgi. Öntanımlı "tr-TR".

.PARAMETER Hiz
  Konuşma hızı çarpanı. 1.0 sesin kendi hızı; Tolga öntanımlı olarak
  dakikada ~116 kelime konuşuyor, bu da 1423 kelimelik anlatımı 12
  dakikaya çıkarıyor. 1.15 civarı, 15 dakikalık üst sınıra pay bırakır.
#>
param(
    [Parameter(Mandatory = $true)][string]$Girdi,
    [Parameter(Mandatory = $true)][string]$Klasor,
    [string]$Ses = "tr-TR",
    [double]$Hiz = 1.0
)

$ErrorActionPreference = "Stop"

# WinRT köprüsü. Bu olmadan System.WindowsRuntimeSystemExtensions
# bulunamıyor ve asenkron işlemler beklenemiyor.
Add-Type -AssemblyName System.Runtime.WindowsRuntime

# WinRT tiplerini PowerShell'e tanıt.
[Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media, ContentType = WindowsRuntime] | Out-Null
[Windows.Storage.Streams.DataReader, Windows.Storage.Streams, ContentType = WindowsRuntime] | Out-Null

# WinRT'nin asenkron işlemlerini senkron beklemek için ölçüt yardımcı.
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object {
        $_.Name -eq 'AsTask' -and
        $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    })[0]

function Wait-WinRt($Islem, $SonucTipi) {
    $asTask = $asTaskGeneric.MakeGenericMethod($SonucTipi)
    $gorev = $asTask.Invoke($null, @($Islem))
    $gorev.Wait(-1) | Out-Null
    $gorev.Result
}

$sentezci = New-Object Windows.Media.SpeechSynthesis.SpeechSynthesizer
$sesler = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices
$secilen = $sesler | Where-Object { $_.Language -like "*$Ses*" } | Select-Object -First 1

if ($null -eq $secilen) {
    Write-Error "[!] '$Ses' icin ses bulunamadi. Yuklu sesler: $(($sesler | ForEach-Object { $_.Language }) -join ', ')"
    exit 1
}
$sentezci.Voice = $secilen
Write-Output "[+] Ses: $($secilen.DisplayName) ($($secilen.Language))"

if (-not (Test-Path $Klasor)) { New-Item -ItemType Directory -Path $Klasor -Force | Out-Null }

$ogeler = Get-Content -Path $Girdi -Raw -Encoding UTF8 | ConvertFrom-Json
$sayac = 0

foreach ($oge in $ogeler) {
    $sayac++
    $hedef = Join-Path $Klasor "$($oge.ad).wav"

    # Hız yalnızca SSML ile ayarlanabiliyor; düz metin çağrısında
    # sesin kendi hızı neyse o kalıyor.
    $kacisli = [System.Security.SecurityElement]::Escape($oge.metin)
    $ssml = @"
<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='tr-TR'>
<prosody rate='$($Hiz.ToString([System.Globalization.CultureInfo]::InvariantCulture))'>$kacisli</prosody>
</speak>
"@
    $akis = Wait-WinRt $sentezci.SynthesizeSsmlToStreamAsync($ssml) ([Windows.Media.SpeechSynthesis.SpeechSynthesisStream])
    $okuyucu = New-Object Windows.Storage.Streams.DataReader($akis.GetInputStreamAt(0))
    Wait-WinRt $okuyucu.LoadAsync([uint32]$akis.Size) ([uint32]) | Out-Null
    $tampon = New-Object byte[] $akis.Size
    $okuyucu.ReadBytes($tampon)
    $okuyucu.Dispose()
    [System.IO.File]::WriteAllBytes($hedef, $tampon)

    Write-Host -NoNewline "`r    $sayac/$($ogeler.Count)  "
}

Write-Host ""
Write-Output "[+] $sayac WAV yazildi: $Klasor"
