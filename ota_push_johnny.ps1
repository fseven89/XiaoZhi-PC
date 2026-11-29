param(
    [int]$Port = 8090
)

$root = "C:\XiaoZhi-PC"
$fwDir = Join-Path $root "xiaozhi-esp32"
$binPath = Join-Path $fwDir "build\xiaozhi.bin"

Write-Host "=== 1. СБОРКА СВЕЖЕГО XIAOZHI.BIN ДЛЯ OTA ПО WI-FI ==="
docker run --rm `
  -v "C:\XiaoZhi-PC\xiaozhi-esp32:/project" `
  -w /project `
  espressif/idf:release-v6.0 `
  bash -c "ninja -C build all"

if (($LASTEXITCODE -ne 0) -or (-not (Test-Path $binPath))) {
    Write-Host "[FAIL] Ошибка сборки xiaozhi.bin для OTA" -ForegroundColor Red
    exit 1
}

$localIp = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -like "192.168.*" -and $_.PrefixOrigin -ne "WellKnown" } | Select-Object -First 1).IPAddress
$otaUrl = "http://${localIp}:${Port}/xiaozhi.bin"

Write-Host ""
Write-Host "=== 2. ПРОВЕРКА OTA-СЕРВЕРА (внутри bridge_watchdog.py) ==="
Write-Host "URL: $otaUrl"

$portOpen = Test-NetConnection -ComputerName 127.0.0.1 -Port $Port -WarningAction SilentlyContinue
if (-not $portOpen.TcpTestSucceeded) {
    Write-Host "[FAIL] Порт $Port не открыт. Запустите bridge_watchdog.py" -ForegroundColor Red
    exit 1
}

try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/xiaozhi.bin" -Method HEAD -TimeoutSec 5 -UseBasicParsing
    if ($r.StatusCode -eq 200) {
        Write-Host "[OK] Сервер отдаёт xiaozhi.bin (HTTP 200, $($r.Headers['Content-Length']) bytes)" -ForegroundColor Green
    }
} catch {
    Write-Host "[FAIL] Сервер не отвечает: $_" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "=== ГОТОВО ===" -ForegroundColor Cyan
Write-Host "Скажите Джонни: «Джонни, обнови прошивку» (self.upgrade_firmware_local)" -ForegroundColor Cyan
