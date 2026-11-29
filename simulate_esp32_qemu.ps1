# simulate_esp32_qemu.ps1 — v3 (tmp-file approach)
# Без param(), без CRLF, bash читает .sh файл.

$RunSeconds = if ($env:QEMU_RUN_SECONDS) { [int]$env:QEMU_RUN_SECONDS } else { 12 }

function Show-StepResult {
    param([bool]$Success, [string]$Message)
    Write-Host ""
    if ($Success) {
        Write-Host '============================================================' -ForegroundColor Green
        Write-Host " [ OK / VYPOLNENO ]  $Message" -ForegroundColor Green
        Write-Host '============================================================' -ForegroundColor Green
    } else {
        Write-Host '============================================================' -ForegroundColor Red
        Write-Host " [ FAIL / ERROR ]  $Message" -ForegroundColor Red
        Write-Host '============================================================' -ForegroundColor Red
    }
}

$fwDir = "C:\XiaoZhi-PC\xiaozhi-esp32"
Write-Host "=== START VIRTUAL ESP32-S3 (QEMU) ${RunSeconds}sec ===" -ForegroundColor Cyan
Write-Host "Real device COM6 NOT touched."

$sdkProd = Join-Path $fwDir "sdkconfig"
$sdkQemu = Join-Path $fwDir "sdkconfig.qemu"
if (-not (Test-Path $sdkProd)) {
    Show-StepResult -Success $false -Message "sdkconfig not found. Run build first."
    exit 1
}

$cfgText = Get-Content -Path $sdkProd -Raw -Encoding UTF8
$cfgText = $cfgText -replace "CONFIG_SPIRAM_MODE_OCT=y", "# CONFIG_SPIRAM_MODE_OCT is not set`nCONFIG_SPIRAM_MODE_QUAD=y"
[System.IO.File]::WriteAllText($sdkQemu, $cfgText, (New-Object System.Text.UTF8Encoding($false)))

# Собираем bash-скрипт
$scriptLines = @(
    'set -e',
    'idf.py -B build_qemu -D SDKCONFIG=/project/sdkconfig.qemu build',
    'esptool --chip esp32s3 merge-bin -o /tmp/qemu_merged.bin -f raw --flash-mode dio --flash-freq 80m --flash-size 16MB 0x0 build_qemu/bootloader/bootloader.bin 0x8000 build_qemu/partition_table/partition-table.bin 0xd000 build_qemu/ota_data_initial.bin 0x20000 build_qemu/xiaozhi.bin 0x800000 build/generated_assets.bin',
    'dd if=/dev/zero bs=1M count=16 of=/tmp/qemu_flash.bin 2>/dev/null',
    'dd if=/tmp/qemu_merged.bin of=/tmp/qemu_flash.bin conv=notrunc 2>/dev/null',
    'echo "=== QEMU RUNNING (${RunSeconds}s) ==="',
    "timeout ${RunSeconds}s qemu-system-xtensa -nographic -machine esp32s3 -m 8M -drive file=/tmp/qemu_flash.bin,if=mtd,format=raw -global driver=timer.esp32s3.timg,property=wdt_disable,value=true || true"
)
$scriptContent = ($scriptLines -join "`n") + "`n"

# tmp .sh файл с LF-only
$tmpScript = Join-Path $env:TEMP "qemu_build_$(Get-Date -Format 'yyyyMMddHHmmssfff').sh"
[System.IO.File]::WriteAllText($tmpScript, $scriptContent, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "[INFO] bash script: $tmpScript"

try {
    docker run --rm `
        -v "${fwDir}:/project" `
        -v "${tmpScript}:/tmp/build.sh:ro" `
        -w /project `
        espressif/idf:release-v6.0 `
        bash /tmp/build.sh
    $dockerRc = $LASTEXITCODE
} finally {
    Remove-Item $tmpScript -Force -ErrorAction SilentlyContinue
    Remove-Item $sdkQemu -Force -ErrorAction SilentlyContinue
}

$simOk = ($dockerRc -eq 0)
Show-StepResult -Success $simOk -Message "QEMU simulation finished (docker rc=$dockerRc)"
if (-not $simOk) { exit 1 }
