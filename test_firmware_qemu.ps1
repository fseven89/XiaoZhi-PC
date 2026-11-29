# test_firmware_qemu.ps1 — v3 (tmp-file approach)
$Seconds = if ($env:QEMU_RUN_SECONDS) { [int]$env:QEMU_RUN_SECONDS } else { 12 }

$fwDir = "C:\XiaoZhi-PC\xiaozhi-esp32"
Write-Host "=== 1. BUILD QEMU FLASH IMAGE (16MB) ===" -ForegroundColor Cyan

$scriptLines = @(
    'set -e',
    'esptool --chip esp32s3 merge-bin -o build/qemu_flash.bin --pad-to-size 16MB 0x0 build/bootloader/bootloader.bin 0x8000 build/partition_table/partition-table.bin 0xd000 build/ota_data_initial.bin 0x20000 build/xiaozhi.bin',
    'echo "=== 2. START QEMU ${Seconds}s ==="',
    "timeout -s INT ${Seconds}s qemu-system-xtensa -nographic -machine esp32s3 -m 8M -global driver=esp32s3.psram,property=size,value=8388608 -global driver=esp32s3.psram,property=mode,value=octal -drive file=build/qemu_flash.bin,if=mtd,format=raw -nic user,model=open_eth -serial mon:stdio || true"
)
$scriptContent = ($scriptLines -join "`n") + "`n"

$tmpScript = Join-Path $env:TEMP "qemu_test_$(Get-Date -Format 'yyyyMMddHHmmssfff').sh"
[System.IO.File]::WriteAllText($tmpScript, $scriptContent, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "[INFO] bash script: $tmpScript"

try {
    docker run --rm `
        -v "${fwDir}:/project" `
        -v "${tmpScript}:/tmp/qemu_test.sh:ro" `
        -w /project `
        espressif/idf:release-v6.0 `
        bash /tmp/qemu_test.sh
} finally {
    Remove-Item $tmpScript -Force -ErrorAction SilentlyContinue
}

Write-Host "`n[OK] QEMU test finished" -ForegroundColor Green
