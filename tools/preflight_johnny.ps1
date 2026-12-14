# preflight_johnny.ps1 — предполётная проверка перед выходом на работу
#
# Назначение: за 20 секунд ответить на вопрос «будет ли Джонни работать,
# пока меня нет дома». Проверяет то, что реально нужно для работы голосом
# с чужой сети: контур ПК поднят, мост держит облако, сервисы отвечают,
# плата отдаёт телеметрию, диск и бэкапы в порядке.
#
# Запуск:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\preflight_johnny.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\preflight_johnny.ps1 -Fix
#     -Fix: если контур лежит, поднимет его через sync_johnny.ps1
#
# Ничего не меняет, кроме режима -Fix. Никаких секретов не печатает.
# Совместим с Windows PowerShell 5.1 и PowerShell 7.

param([switch]$Fix)

$root = 'C:\XiaoZhi-PC'
$blockers = New-Object System.Collections.Generic.List[string]
$warnings = New-Object System.Collections.Generic.List[string]
$lines = New-Object System.Collections.Generic.List[string]

function Add-Line([string]$level, [string]$name, [string]$detail) {
    $mark = '[ OK ]'
    if ($level -eq 'warn') { $mark = '[WARN]' }
    if ($level -eq 'fail') { $mark = '[FAIL]' }
    $lines.Add(('{0} {1,-34} {2}' -f $mark, $name, $detail))
}

Write-Host '============================================================' -ForegroundColor Cyan
Write-Host '  ПРЕДПОЛЁТНАЯ ПРОВЕРКА XIAOZHI-PC (перед выходом на работу)' -ForegroundColor Cyan
Write-Host ('  ' + (Get-Date -Format 'dd.MM.yyyy HH:mm:ss')) -ForegroundColor Cyan
Write-Host '============================================================' -ForegroundColor Cyan

# --- 1. Контур ПК ---
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host '[WARN] Запущено без прав администратора — CommandLine процессов недоступен, проверка синглтонов будет приблизительной. Запустите от админа.' -ForegroundColor Yellow
}
$procs = Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" -ErrorAction SilentlyContinue
$scripts = @()
foreach ($p in $procs) {
    if ($p.CommandLine -and ($p.CommandLine -match '([A-Za-z0-9_\-]+\.py)')) { $scripts += $Matches[1] }
}
$want = @('bridge_watchdog.py', 'mcp_pipe.py', 'pc_agent.py', 'esp32_serial_logger.py', 'ntfy_inbox_listener.py')
if ($scripts.Count -eq 0 -and -not $isAdmin) {
    Add-Line 'warn' 'Синглтоны (без админа)' 'CommandLine недоступен — запустите от админа для точной проверки'
} else {
    $missing = @()
    foreach ($w in $want) { if ($scripts -notcontains $w) { $missing += $w } }
    if ($missing.Count -eq 0) {
        Add-Line 'ok' 'Синглтоны (5 логических)' ('все на месте; строк в списке процессов: ' + $scripts.Count)
    } else {
        Add-Line 'fail' 'Синглтоны' ('нет: ' + ($missing -join ', '))
        $blockers.Add('Не подняты процессы: ' + ($missing -join ', ') + '. Запустите: .\sync_johnny.ps1')
    }
}

# --- 2. Порты ---
$ports = @{ 8090 = 'OTA-сервер'; 8010 = 'Silero TTS'; 8123 = 'Home Assistant'; 8787 = 'Inbox'; 11434 = 'Ollama' }
$closed = @()
foreach ($k in $ports.Keys) {
    $c = Get-NetTCPConnection -LocalPort $k -State Listen -ErrorAction SilentlyContinue
    if (-not $c) { $closed += ("$k ($($ports[$k]))") }
}
if ($closed.Count -eq 0) {
    Add-Line 'ok' 'Порты' '8090, 8010, 8123, 8787, 11434 слушают'
} else {
    Add-Line 'fail' 'Порты' ('закрыты: ' + ($closed -join ', '))
    $blockers.Add('Не слушают порты: ' + ($closed -join ', '))
}

# --- 3. Мост: живость туннеля к облаку ---
$hb = Join-Path $root 'logs\mcp_pipe.heartbeat'
if (Test-Path $hb) {
    $age = [int]((Get-Date) - (Get-Item $hb).LastWriteTime).TotalSeconds
    if ($age -le 60) {
        Add-Line 'ok' 'Мост (heartbeat)' ("возраст $age с")
    } else {
        Add-Line 'fail' 'Мост (heartbeat)' ("устарел: $age с")
        $blockers.Add("Heartbeat моста устарел ($age с) — мост не держит облако.")
    }
} else {
    Add-Line 'fail' 'Мост (heartbeat)' 'файла нет'
    $blockers.Add('Нет файла logs\mcp_pipe.heartbeat — труба не работала.')
}
$pipeLog = Join-Path $root 'logs\mcp_pipe.log'
if (Test-Path $pipeLog) {
    $lastOk = (Select-String -Path $pipeLog -Pattern 'Подключено к XiaoZhi' -ErrorAction SilentlyContinue | Select-Object -Last 1)
    if ($lastOk) { Add-Line 'ok' 'Мост: подключение' $lastOk.Line.Trim() } else { Add-Line 'warn' 'Мост: подключение' 'в журнале нет строк подключения' }
}

# --- 4. Облако: пульс и состояние ---
$envFile = Join-Path $root '.env'
$secret = ''
if (Test-Path $envFile) {
    $m = Select-String -Path $envFile -Pattern '^CLOUD_HEARTBEAT_SECRET\s*=\s*(.+)$'
    if ($m) { $secret = $m.Matches.Groups[1].Value.Trim() }
}
$vps = ''
if (Test-Path $envFile) {
    $m2 = Select-String -Path $envFile -Pattern '^CLOUD_VPS_URL\s*=\s*(.+)$'
    if ($m2) { $vps = $m2.Matches.Groups[1].Value.Trim().TrimEnd('/') }
}
if ($secret -and $vps) {
    try {
        $st = Invoke-RestMethod -Uri "$vps/sbge-status" -Headers @{ 'X-SBGE-Token' = $secret } -TimeoutSec 20
        if ($st.status -eq 'ONLINE' -and $st.age_min -lt 2) {
            Add-Line 'ok' 'Облако (пульс)' ("status=$($st.status), возраст $($st.age_ms) мс")
        } else {
            Add-Line 'warn' 'Облако (пульс)' ("status=$($st.status), возраст $($st.age_min) мин")
            $warnings.Add('Облако видит пульс с задержкой — проверьте мост.')
        }
    } catch {
        Add-Line 'fail' 'Облако (пульс)' ('нет ответа: ' + $_.Exception.Message)
        $blockers.Add('Облачный сторож не отвечает — тревоги и пульс не работают.')
    }
} else {
    Add-Line 'warn' 'Облако (пульс)' 'нет CLOUD_HEARTBEAT_SECRET или CLOUD_VPS_URL в .env'
}

# --- 5. Docker ---
$dockerOut = (& docker ps --format '{{.Names}}' 2>&1) -join ' '
if ($LASTEXITCODE -eq 0) {
    $cnt = 0
    foreach ($n in @('xiaozhi-silero-tts', 'xiaozhi-homeassistant', 'xiaozhi-docker-sandbox')) {
        if ($dockerOut -like ('*' + $n + '*')) { $cnt++ }
    }
    if ($cnt -eq 3) { Add-Line 'ok' 'Docker' '3 контейнера работают' }
    else { Add-Line 'warn' 'Docker' ("работает $cnt из 3"); $warnings.Add('Не все три контейнера подняты.') }
} else {
    Add-Line 'fail' 'Docker' 'демон не отвечает'
    $blockers.Add('Docker Desktop не работает — нет Home Assistant и TTS.')
}

# --- 6. Плата: порт и телеметрия ---
$portsList = [System.IO.Ports.SerialPort]::GetPortNames()
if ($portsList -contains 'COM6') {
    Add-Line 'ok' 'Плата: COM6' 'порт присутствует'
} else {
    Add-Line 'warn' 'Плата: COM6' 'порта нет (колонка отключена от ПК?)'
    $warnings.Add('COM6 отсутствует: живой лог платы недоступен. Работа голосом при этом возможна.')
}
$live = Join-Path $root 'logs\esp32_live.log'
if (Test-Path $live) {
    $tail = Get-Content $live -Tail 200 -ErrorAction SilentlyContinue
    $lastTs = ''
    $sram = ''
    $bat = ''
    foreach ($l in $tail) {
        if ($l -match '^\[(\d{4}-\d{2}-\d{2} [\d:]+)\]') { $lastTs = $Matches[1] }
        if ($l -match 'free sram:\s*(\d+)') { $sram = $Matches[1] }
        if ($l -match 'level:\s*(\d+)') { $bat = $Matches[1] }
    }
    $ageMin = 0
    if ($lastTs) {
        try { $ageMin = [int]((Get-Date) - [datetime]::ParseExact($lastTs, 'yyyy-MM-dd HH:mm:ss', $null)).TotalMinutes } catch { $ageMin = -1 }
    }
    if ($ageMin -ge 0 -and $ageMin -le 5) {
        Add-Line 'ok' 'Плата: телеметрия' ("свежая; SRAM $sram Б, АКБ $bat%")
    } else {
        Add-Line 'warn' 'Плата: телеметрия' ("последняя запись: $lastTs")
    }
    $guru = 0
    $cut = (Get-Date).AddHours(-24)
    foreach ($l in (Get-Content $live -ErrorAction SilentlyContinue)) {
        if ($l -match '^\[(\d{4}-\d{2}-\d{2} [\d:]+)\]') {
            try { if ([datetime]::ParseExact($Matches[1], 'yyyy-MM-dd HH:mm:ss', $null) -ge $cut -and $l -match 'Guru Meditation') { $guru++ } } catch { }
        }
    }
    if ($guru -eq 0) { Add-Line 'ok' 'Паники ядра (сутки)' 'нет' } else { Add-Line 'warn' 'Паники ядра (сутки)' ("найдено: $guru"); $warnings.Add('За сутки были паники ядра.') }
}

# --- 7. Питание и диск ПК ---
$b = Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue
if ($b) {
    $plugged = ($b.BatteryStatus -ge 2)
    if ($plugged) { Add-Line 'ok' 'Питание ПК' ("от сети, заряд $($b.EstimatedChargeRemaining)%") }
    else { Add-Line 'warn' 'Питание ПК' ("от батареи, $($b.EstimatedChargeRemaining)%"); $warnings.Add('Ноутбук на батарее — может выключиться. Подключите питание.') }
}
$d = Get-PSDrive C
Add-Line 'ok' 'Диск C' ([string]::Format('свободно {0} ГБ', [math]::Round($d.Free / 1GB, 1)))

# --- 8. Бэкапы и репозиторий ---
$bk = Get-ChildItem (Join-Path $root 'backups') -File -ErrorAction SilentlyContinue
$bkSum = ($bk | Measure-Object Length -Sum).Sum
Add-Line 'ok' 'Бэкапы' ("$($bk.Count) файлов, $([math]::Round($bkSum / 1MB, 0)) МБ")
Push-Location $root
$dirty = (git status --porcelain 2>$null | Measure-Object).Count
Pop-Location
if ($dirty -eq 0) { Add-Line 'ok' 'Git' 'дерево чистое' } else { Add-Line 'warn' 'Git' ("незакоммичено: $dirty"); $warnings.Add('Есть незакоммиченные изменения.') }

# --- 9. Автозапуск (важно для сценария «на работе») ---
$task = Get-ScheduledTask -TaskName 'XiaoZhi-MCP-Bridge' -ErrorAction SilentlyContinue
if ($task) {
    if ($task.State -eq 'Disabled') {
        Add-Line 'warn' 'Автозапуск контура' 'задача XiaoZhi-MCP-Bridge отключена'
        $warnings.Add('Автозапуск отключён: если ноутбук перезагрузится, контур не поднимется сам.')
    } else {
        Add-Line 'ok' 'Автозапуск контура' ("состояние: $($task.State)")
    }
} else {
    Add-Line 'warn' 'Автозапуск контура' 'задача не найдена'
}

# --- Итог ---
Write-Host ''
foreach ($l in $lines) {
    $color = 'Green'
    if ($l -like '[WARN]*') { $color = 'Yellow' }
    if ($l -like '[FAIL]*') { $color = 'Red' }
    Write-Host $l -ForegroundColor $color
}
Write-Host ''
Write-Host '------------------------------------------------------------' -ForegroundColor Cyan
if ($blockers.Count -eq 0) {
    Write-Host ' ГОТОВ К РАБОТЕ: контур поднят, облако видит ПК, инструменты доступны.' -ForegroundColor Green
} else {
    Write-Host ' ЕСТЬ БЛОКЕРЫ:' -ForegroundColor Red
    foreach ($x in $blockers) { Write-Host ('   - ' + $x) -ForegroundColor Red }
}
if ($warnings.Count -gt 0) {
    Write-Host ' Предупреждения:' -ForegroundColor Yellow
    foreach ($x in $warnings) { Write-Host ('   - ' + $x) -ForegroundColor Yellow }
}
Write-Host '------------------------------------------------------------' -ForegroundColor Cyan
Write-Host ' Напоминание: OTA и живой лог COM6 работают только дома.' -ForegroundColor Gray
Write-Host ' Обновление прошивки извне невозможно (URL захардкожен на 192.168.0.6).' -ForegroundColor Gray

if ($Fix -and $blockers.Count -gt 0) {
    Write-Host ''
    Write-Host ' Режим -Fix: поднимаю контур через sync_johnny.ps1...' -ForegroundColor Yellow
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'sync_johnny.ps1')
    Write-Host ' Повторите проверку без -Fix, чтобы увидеть итог.' -ForegroundColor Yellow
}

if ($blockers.Count -gt 0) { exit 1 } else { exit 0 }
