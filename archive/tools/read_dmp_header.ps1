# tools\read_dmp_header.ps1 — читает код ошибки BSOD из MEMORY.DMP
# Запуск ОТ АДМИНА: powershell -ExecutionPolicy Bypass -File C:\XiaoZhi-PC\tools\read_dmp_header.ps1
$ErrorActionPreference = 'Stop'
$out = 'C:\XiaoZhi-PC\logs\dump_analysis.txt'
$fs = [System.IO.File]::Open('C:\Windows\MEMORY.DMP', 'Open', 'Read', 'ReadWrite')
$buf = New-Object byte[] 512
[void]$fs.Read($buf, 0, 512)
$fs.Close()

$lines = @()
$lines += "=== Заголовок MEMORY.DMP: $(Get-Date -Format 'dd.MM.yyyy HH:mm') ==="
$lines += "Signature:    " + [System.Text.Encoding]::ASCII.GetString($buf, 0, 8)
$lines += "BugcheckCode: 0x{0:X8}" -f [BitConverter]::ToUInt32($buf, 0x40)
$lines += "Param1:       0x{0:X16}" -f [BitConverter]::ToUInt64($buf, 0x48)
$lines += "Param2:       0x{0:X16}" -f [BitConverter]::ToUInt64($buf, 0x50)
$lines += "Param3:       0x{0:X16}" -f [BitConverter]::ToUInt64($buf, 0x58)
$lines += "Param4:       0x{0:X16}" -f [BitConverter]::ToUInt64($buf, 0x60)

$lines | ForEach-Object { Write-Host $_ }
$lines | Out-File $out -Append -Encoding UTF8