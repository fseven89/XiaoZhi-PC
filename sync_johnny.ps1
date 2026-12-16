param(
    [switch]$GitPush,
    [string]$CommitMsg = "Sync Johnny v4.1: UTF-8 fix, Telegram primary, BLE radar, no deep sleep"
)

$ErrorActionPreference = "Stop"
$root = "C:\XiaoZhi-PC"
$py = "$root\venv\Scripts\python.exe"
$pytest = "$root\venv\Scripts\pytest.exe"
$pythonw = "$root\venv\Scripts\pythonw.exe"
# 08.12: вариант B — pythonw форкается (даёт дублей сторожей). Сторож запускаем
# через python.exe с CREATE_NO_WINDOW (0x08000000) — без окна и без форка.
$pythonNoWin = "$root\venv\Scripts\python.exe"
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host '[WARN] Запущено без прав администратора — CommandLine процессов недоступен, сторож может не убиться.' -ForegroundColor Yellow
    Write-Host '[WARN] Для надёжного перезапуска контура запустите sync_johnny.ps1 от администратора.' -ForegroundColor Yellow
}
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  ЕДИНАЯ СИНХРОНИЗАЦИЯ ПРОЕКТА XIAOZHI-PC (JOHNNY v5)" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

Write-Host "`n[1/5] Проверка синтаксиса и прогон pytest..." -ForegroundColor Yellow
& $py -m py_compile "$root\pc_agent.py" "$root\bridge_watchdog.py" "$root\ntfy_inbox_listener.py" "$root\mcp_pipe.py" (Get-ChildItem "$root\core" -Recurse -Filter '*.py' | ForEach-Object { $_.FullName })  # core = библиотечные модули (P2.17)
# basetemp — уникальный на запуск (иначе занятая/битая папка ломает старт); старые — подчищаем
Get-ChildItem $env:TEMP -Filter 'pytest-xz-*' -Directory -EA SilentlyContinue | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-1) } | Remove-Item -Recurse -Force -EA SilentlyContinue
& $pytest -q "$root\tests" --basetemp="$env:TEMP\pytest-xz-$PID"
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERR] Тесты не пройдены! Синхронизация остановлена." -ForegroundColor Red
    exit 1
}
Write-Host "`n[1b/5] Линтер документации (lint_docs.ps1)..." -ForegroundColor Yellow
pwsh -NoProfile -ExecutionPolicy Bypass -File "$root\tools\lint_docs.ps1"
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERR] Документация не прошла линтер. Синхронизация остановлена." -ForegroundColor Red
    exit 1
}
Write-Host "`n[1c/5] Проверка фактов (check_docs.ps1)..." -ForegroundColor Yellow
pwsh -NoProfile -ExecutionPolicy Bypass -File "$root\tools\check_docs.ps1"
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERR] Факты в docs не соответствуют замерам. Синхронизация остановлена." -ForegroundColor Red
    exit 1
}
Write-Host "`n[2/5] Перезапуск фонового моста (bridge_watchdog.py)..." -ForegroundColor Yellow
if (-not $isAdmin) {
    Write-Host '[WARN] Без админа процессы не убиваются (CommandLine пуст) — пропускаю рестарт, чтобы не плодить дублей.' -ForegroundColor Yellow
} else {
    Get-CimInstance Win32_Process | Where-Object {
        ($_.Name -match "python") -and ($_.CommandLine -match "bridge_watchdog|mcp_pipe|ntfy_inbox_listener|esp32_serial_logger|pc_agent")
    } | ForEach-Object {
        Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 1
}
Start-Sleep -Seconds 1
if (-not (Get-Process pythonw, python -ErrorAction SilentlyContinue)) { Remove-Item C:\XiaoZhi-PC\logs\watchdog.lock -ErrorAction SilentlyContinue }
$taskName = 'XiaoZhi-MCP-Bridge'
$startedViaTask = $false
try {
    # Ждём завершения старой задачи с таймаутом 30 с (иначе цикл висит намертво)
    $waitSec = 0
    while ((Get-ScheduledTask -TaskName 'XiaoZhi-MCP-Bridge' -ErrorAction SilentlyContinue).State -eq 'Running' -and $waitSec -lt 30) {
        Start-Sleep -Seconds 1
        $waitSec++
    }
    if ($waitSec -ge 30) { Write-Host "[WARN] Задача не завершилась за 30 с — запускаю поверх" -ForegroundColor Yellow }
    Start-ScheduledTask -TaskName $taskName -ErrorAction Stop
    $startedViaTask = $true
} catch {
    $startedViaTask = $false
}
if (-not $startedViaTask) {
    Start-Process -FilePath $pythonNoWin -ArgumentList "$root\bridge_watchdog.py" -WorkingDirectory $root -WindowStyle Hidden
     Write-Host "[!] Задача планировщика отключена - сторож запущен напрямую." -ForegroundColor Yellow
}
Write-Host "[OK] Сторож перезапущен (OTA :8090)." -ForegroundColor Green

Write-Host "`n[2b/5] Контроль синглтонов: логические процессы (правило 7)..." -ForegroundColor Yellow
# P1.4: ждём готовности OTA :8090 вместо slep 25 с (опрос каждые 2 с, максимум 20 с)
$otaReady = $false
$otaWait = 0
while ($otaWait -lt 20) {
    try {
        $null = Invoke-WebRequest -Uri 'http://127.0.0.1:8090/xiaozhi.bin.sha256' -UseBasicParsing -TimeoutSec 2
        $otaReady = $true
        break
    } catch {
        Start-Sleep -Seconds 2
        $otaWait += 2
    }
}
if ($otaReady) {
    Write-Host "[OK] OTA :8090 готов за $otaWait с" -ForegroundColor Green
} else {
    Write-Host "[WARN] OTA :8090 не ответил за 20 с — проверяю вручную" -ForegroundColor Yellow
}
$pyHome = 'C:\Python315'
$cfg = Join-Path $root 'venv\pyvenv.cfg'
if (Test-Path $cfg) {
    $m = Select-String -Path $cfg -Pattern '^home\s*=\s*(.+)$' | Select-Object -First 1
    if ($m) { $pyHome = $m.Matches[0].Groups[1].Value.Trim() }
}
$logical = Get-CimInstance Win32_Process -Filter "Name='python.exe' or Name='pythonw.exe'" |
    Where-Object { $_.ExecutablePath -in @("$pyHome\python.exe", "$pyHome\pythonw.exe") } |
    ForEach-Object { if ($_.CommandLine -match '([^\\ ]+\.py)') { $Matches[1] } }
if (-not $logical) {
    Write-Host "[ВНИМАНИЕ] Логических процессов нет - сторож не поднялся?" -ForegroundColor Red
} else {
    $dupes = $logical | Group-Object | Where-Object { $_.Count -gt 1 }
    if ($dupes) {
        Write-Host "[ВНИМАНИЕ] Дубли логических процессов:" -ForegroundColor Red
        $dupes | ForEach-Object { Write-Host ("  {0} x {1}" -f $_.Count, $_.Name) -ForegroundColor Red }
    } else {
        Write-Host ("[OK] По одному экземпляру: " + (($logical | Sort-Object -Unique) -join ", ")) -ForegroundColor Green
    }
}

Write-Host "`n[3/5] Сборка единого слепка памяти (workspace\MASTER_CONTEXT.md)..." -ForegroundColor Yellow
$ctx = New-Object System.Text.StringBuilder
$null = $ctx.AppendLine("# XIAOZHI-PC (ЭНГРАММА ДЖОННИ) — ЕДИНЫЙ СЛЕПОК КОНТЕКСТА")
$null = $ctx.AppendLine("> Статус: 🟡 живой · Обновлено: $(Get-Date -Format 'yyyy-MM-dd')")
$null = $ctx.AppendLine("Обновлено: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')`n")

if (Test-Path "$root\DEV_RULES.md") { $null = $ctx.AppendLine((Get-Content "$root\DEV_RULES.md" -Raw -Encoding UTF8) + "`n---`n") }
if (Test-Path "$root\workspace\ROADMAP_V42_IDEAS.md") { $null = $ctx.AppendLine((Get-Content "$root\workspace\ROADMAP_V42_IDEAS.md" -Raw -Encoding UTF8) + "`n---`n") }
if (Test-Path "$root\ARCHITECTURE.md") { $null = $ctx.AppendLine((Get-Content "$root\ARCHITECTURE.md" -Raw -Encoding UTF8) + "`n---`n") }
if (Test-Path "$root\HARDWARE_PASSPORT.md") { $null = $ctx.AppendLine((Get-Content "$root\HARDWARE_PASSPORT.md" -Raw -Encoding UTF8) + "`n---`n") }

if (Test-Path "$root\workspace\lessons_learned.json") {
    $null = $ctx.AppendLine("## ПРАВИЛА САМООБУЧЕНИЯ (lessons_learned.json)`n```json")
    $null = $ctx.AppendLine((Get-Content "C:\XiaoZhi-PC\workspace\lessons_learned.json" -Raw -Encoding UTF8))
    $null = $ctx.AppendLine("````n---`n")
}

if (Test-Path "$root\workspace\notes.md") {
    $null = $ctx.AppendLine("## ЗАМЕТКИ И ИДЕИ (notes.md, последние 80 строк)")
    $notesTail = (Get-Content "$root\workspace\notes.md" -Tail 80 -Encoding UTF8) -join "`n"
    $null = $ctx.AppendLine($notesTail + "`n---`n")
}

[System.IO.File]::WriteAllText("$root\workspace\MASTER_CONTEXT.md", $ctx.ToString(), [System.Text.UTF8Encoding]::new($false))
Write-Host "[OK] Слепок сохранён: C:\XiaoZhi-PC\workspace\MASTER_CONTEXT.md" -ForegroundColor Green

if ($GitPush) {
    Write-Host "`n[4/5] Фиксация и отправка изменений на GitHub..." -ForegroundColor Yellow
    Set-Location $root
    git add -A
    git commit -m $CommitMsg 2>$null
    git push origin main
} else {
    Write-Host "`n[4/5] GitHub Push пропущен (запустите с флагом -GitPush для отправки в облако)." -ForegroundColor DarkGray
}


Write-Host "`n[5/5] СИНХРОНИЗАЦИЯ УСПЕШНО ЗАВЕРШЕНА!" -ForegroundColor Green