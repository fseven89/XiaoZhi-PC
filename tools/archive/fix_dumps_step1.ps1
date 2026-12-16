# tools\fix_dumps_step1.ps1 — Этап 1 диагностики WHEA/BSOD
# Запуск ОТ АДМИНА: правый клик PowerShell -> "Запуск от имени администратора"
# Что делает:
#   1. Включает минидампы (CrashDumpEnabled=3) — следующие BSOD дадут лёгкий дамп
#   2. Извлекает из MEMORY.DMP код ошибки и имена модулей (грубый анализ без WinDbz)
#   3. Пишет результат в logs\dump_analysis.txt
# Откат: см. конец файла (комментарий)

$ErrorActionPreference = 'Stop'
$out = 'C:\XiaoZhi-PC\logs\dump_analysis.txt'

# --- проверка админа ---
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host 'НУЖЕН ЗАПУСК ОТ АДМИНА. Правый клик PowerShell -> Запуск от имени администратора.' -ForegroundColor Red
    exit 1
}

"=== Этап 1 диагностики: $(Get-Date -Format 'dd.MM.yyyy HH:mm') ===" | Out-File $out -Encoding UTF8

# --- 1. Включаем минидампы ---
$cc = 'HKLM:\SYSTEM\CurrentControlSet\Control\CrashControl'
$before = (Get-ItemProperty $cc).CrashDumpEnabled
Set-ItemProperty $cc -Name CrashDumpEnabled -Value 3 -Type DWord   # 3 = минидамп (8 МБ)
Set-ItemProperty $cc -Name AutoReboot -Value 1 -Type DWord
Set-ItemProperty $cc -Name LogEvent -Value 1 -Type DWord
$after = (Get-ItemProperty $cc).CrashDumpEnabled
"1. CrashDumpEnabled: $before -> $after (3=минидамп)" | Out-File $out -Append -Encoding UTF8
if ($after -eq 3) { "   OK: следующие BSOD создадут C:\Windows\Minidump\*.dmp" | Out-File $out -Append -Encoding UTF8 }

# --- 2. Анализ MEMORY.DMP (грубый: код ошибки + модули) ---
$dmp = 'C:\Windows\MEMORY.DMP'
if (Test-Path $dmp) {
    $fi = Get-Item $dmp
    "2. MEMORY.DMP: $([math]::Round($fi.Length/1GB,2)) ГБ от $($fi.LastWriteTime)" | Out-File $out -Append -Encoding UTF8

    # Заголовок дампа: сигнатура PAGE + код ошибки по смещению 0x38 (64-bit) / 0xF88 (для заголовка)
    $fs = [System.IO.File]::Open($dmp, 'Open', 'Read', 'ReadWrite')
    $buf = New-Object byte[] 4096
    [void]$fs.Read($buf, 0, 4096)
    $sig = [System.Text.Encoding]::ASCII.GetString($buf, 0, 8)
    "   сигнатура: $sig" | Out-File $out -Append -Encoding UTF8
    # BugcheckCode в заголовке: смещение 0x3C (4 байта) для kernel dump
    $bc = [BitConverter]::ToUInt32($buf, 0x3C)
    "   BugcheckCode (заголовок): 0x{0:X8}" -f $bc | Out-File $out -Append -Encoding UTF8

    # Сканирование строк .sys/.dll в первых 200 МБ (поиск виновного модуля)
    $chunk = [long]20MB
    $limit = [long]200MB
    $found = @{}
    $pos = [long]0
    $ascii = [System.Text.Encoding]::ASCII
    while ($pos -lt [math]::Min($fi.Length, $limit)) {
        $len = [math]::Min($chunk, $fi.Length - $pos)
        $b = New-Object byte[] $len
        [void]$fs.Read($b, 0, $len)
        $t = $ascii.GetString($b)
        foreach ($m in [regex]::Matches($t, '[A-Za-z0-9_\-]{2,30}\.(sys|dll)')) {
            $found[$m.Value] = $true
        }
        $pos += $len
    }
    $fs.Close()
    "   модулей найдено: $($found.Count)" | Out-File $out -Append -Encoding UTF8
    "   (первые 40 — кандидаты):" | Out-File $out -Append -Encoding UTF8
    ($found.Keys | Sort-Object | Select-Object -First 40) | Out-File $out -Append -Encoding UTF8
} else {
    "2. MEMORY.DMP не найден" | Out-File $out -Append -Encoding UTF8
}

"=== готово. Результат: $out ===" | Out-File $out -Append -Encoding UTF8
Write-Host "ГОТОВО. Результат в $out" -ForegroundColor Green
Get-Content $out

# ОТКАТ (если нужно вернуть как было):
#   Set-ItemProperty $cc -Name CrashDumpEnabled -Value $before -Type DWord