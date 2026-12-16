# tidy_env.ps1 — наведение порядка в .env: группировка по разделам + отчёт о сиротах.
#   -Check  (по умолчанию) — только показывает план, файл не меняется
#   -Fix                    — делает бэкап и перезаписывает .env (значения сохраняются байт-в-байт)
#
# Значения НИКОГДА не печатаются: только имена ключей и длины значений.
# Ключи, которых нет в карте разделов, не теряются — попадают в «БЕЗ КАТЕГОРИИ» в конце.

param(
    [switch]$Fix,
    [string]$EnvFile = "C:\XiaoZhi-PC\.env"
)

$ErrorActionPreference = "Stop"

# Порядок разделов и состав (новые ключи дописывать сюда)
$sections = [ordered]@{
    '1. МОДЕЛИ И ИИ (каскад: локальный Ollama → облако)' = @(
        'LLM_BASE_URL','LLM_API_KEY','LLM_MODEL',
        'DEEPSEEK_BASE_URL','DEEPSEEK_API_KEY','DEEPSEEK_MODEL',
        'XIAOZHI_MCP_ENDPOINT','DEFAULT_MODE','DEFAULT_CITY'
    )
    '2. ДОМ (Home Assistant)' = @('HA_URL','HA_TOKEN')
    '3. TELEGRAM (бот и релей)' = @(
        'TELEGRAM_BOT_TOKEN','TELEGRAM_ALLOWED_USER_ID','TELEGRAM_API_BASE',
        'TELEGRAM_NOTIFY_URL'          # производный: релей + TELEGRAM_BOT_TOKEN, обновляет rotate_telegram_token.ps1
    )
    '4. ОПОВЕЩЕНИЯ (ntfy)' = @(
        'PHONE_NTFY_TOPIC',
        'NTFY_NOTIFY_URL'              # производный: ntfy.sh + PHONE_NTFY_TOPIC
    )
    '5. ИНБОКС (телефон → Джонни)' = @('INBOX_UPLOAD_TOKEN')
    '6. ОБЛАКО И ПУЛЬС «ДОМ ЖИВ» (P3.27)' = @(
        'CLOUD_HEARTBEAT_URL','CLOUD_HEARTBEAT_SECRET','CLOUD_VPS_URL'
    )
    '7. НЕ ИСПОЛЬЗУЕТСЯ КОДОМ (архив, не удалять без спроса)' = @(
        'LLM_PROVIDER',
        'ROUTER_RV6699_IP','ROUTER_RV6699_USER','ROUTER_RV6699_PASS',
        'ROUTER_RV6699_WIFI_SSID','ROUTER_RV6699_WIFI_PASS',
        'ROUTER_XIAOMI_IP','ROUTER_XIAOMI_USER','ROUTER_XIAOMI_PASS',
        'ROUTER_XIAOMI_WIFI_SSID','ROUTER_XIAOMI_WIFI_PASS'
    )
}

$notes = @{
    '2. ДОМ (Home Assistant)' = '# HA_URL — адрес Home Assistant REST API (не секрет). HA_TOKEN — долгоживущий токен'
    '3. TELEGRAM (бот и релей)'  = '# TELEGRAM_API_BASE — релей (netlify) вместо api.telegram.org; TELEGRAM_NOTIFY_URL — для HA, обновляется tools\rotate_telegram_token.ps1'
    '4. ОПОВЕЩЕНИЯ (ntfy)'       = '# NTFY_NOTIFY_URL — URL для HA rest_command (производный от PHONE_NTFY_TOPIC)'
    '6. ОБЛАКО И ПУЛЬС «ДОМ ЖИВ» (P3.27)' = '# CLOUD_HEARTBEAT_URL — пульс в релей (/beat). CLOUD_VPS_URL — старый Worker, мёртв: оставлен пустым/историческим'
    '7. НЕ ИСПОЛЬЗУЕТСЯ КОДОМ (архив, не удалять без спроса)' = '# Нигде в коде не читаются; упоминаются только в docs/NETWORK.md. Возможный кандидат на вынос в secrets\retired.env'
}

function Read-EnvEntries([string]$path) {
    $entries = New-Object System.Collections.ArrayList
    $pending = New-Object System.Collections.ArrayList
    foreach ($line in (Get-Content $path -Encoding utf8)) {
        if ($line -match '^\s*([A-Za-z0-9_]+)\s*=(.*)$') {
            [void]$entries.Add([pscustomobject]@{
                Key     = $matches[1]
                Value   = $matches[2]
                Comment = ($pending -join "`r`n")
            })
            $pending.Clear()
        } elseif ($line.Trim().Length -gt 0) {
            [void]$pending.Add($line)
        }
    }
    return $entries
}

$entries = Read-EnvEntries $EnvFile

# Ключи-несекреты, которые надо добавить, если их нет в .env
$additions = @{ 'HA_URL' = 'http://127.0.0.1:8123' }
$dupes = $entries | Group-Object Key | Where-Object Count -gt 1

Write-Host ("`.env: строк " + (Get-Content $EnvFile).Count + " | ключей " + $entries.Count)
Write-Host ("Дубликаты: " + $(if ($dupes) { ($dupes | ForEach-Object { "$($_.Name) x$($_.Count)" }) -join ', ' } else { 'нет' }))

$known = @(); foreach ($s in $sections.Keys) { $known += $sections[$s] }
$orphans = $entries | Where-Object { $known -notcontains $_.Key }

Write-Host "`n--- ПЛАН ГРУППИРОВКИ ---"
foreach ($sec in $sections.Keys) {
    $keys = $entries | Where-Object { $sections[$sec] -contains $_.Key }
    if (-not $keys) { continue }
    Write-Host ("`n[{0}]" -f $sec)
    if ($notes.ContainsKey($sec)) { Write-Host ("  " + $notes[$sec]) -ForegroundColor DarkGray }
    foreach ($e in $keys) {
        $state = if ($e.Value.Trim().Length -eq 0) { 'ПУСТО' } else { 'длина ' + $e.Value.Trim().Length }
        Write-Host ("  {0,-26} {1}" -f $e.Key, $state)
    }
}

$missing = @()
foreach ($sec in $sections.Keys) {
    foreach ($k in $sections[$sec]) { if (-not ($entries | Where-Object Key -eq $k)) { $missing += "$k ($sec)" } }
}
if ($orphans) { Write-Host ("`nНЕ ИЗВЕСТНЫЕ КАРТЕ (попадут в конец): " + (($orphans | ForEach-Object Key) -join ', ')) -ForegroundColor Yellow }
if ($missing) { Write-Host ("`nОБЪЯВЛЕНЫ, НО ОТСУТСТВУЮТ В .env: " + ($missing -join ', ')) -ForegroundColor Yellow }

if (-not $Fix) {
    Write-Host "`nЭто только отчёт. Применить: tools\tidy_env.ps1 -Fix" -ForegroundColor Cyan
    exit 0
}

# --- применение ---
$ts = Get-Date -Format 'yyyyMMdd-HHmmss'
$backup = Join-Path (Split-Path $EnvFile) ("backups\.env.$ts.bak")
Copy-Item $EnvFile $backup -Force

$out = New-Object System.Collections.ArrayList
[void]$out.Add("# XiaoZhi-PC — конфигурация контура (единый источник секретов). Обновлено: " + (Get-Date -Format 'yyyy-MM-dd'))
[void]$out.Add("# Правила: значения не печатать; производные ключи не править руками; кодировка UTF-8 без BOM.")
foreach ($sec in $sections.Keys) {
    $keys = $entries | Where-Object { $sections[$sec] -contains $_.Key }
    if (-not $keys) { continue }
    [void]$out.Add("")
    [void]$out.Add("# === " + $sec + " ===")
    if ($notes.ContainsKey($sec)) { [void]$out.Add($notes[$sec]) }
    foreach ($e in $keys) {
        if ($e.Comment) { foreach ($c in ($e.Comment -split "`r`n")) { [void]$out.Add($c) } }
        [void]$out.Add($e.Key + '=' + $e.Value)
    }
    foreach ($k in $sections[$sec]) {
        if (-not ($entries | Where-Object Key -eq $k) -and $additions.ContainsKey($k)) {
            [void]$out.Add($k + '=' + $additions[$k])
            Write-Host ("  [добавлен] " + $k) -ForegroundColor Green
        }
    }
}
if ($orphans) {
    [void]$out.Add("")
    [void]$out.Add("# === 99. БЕЗ КАТЕГОРИИ (нет в карте tools\tidy_env.ps1) ===")
    foreach ($e in $orphans) { [void]$out.Add($e.Key + '=' + $e.Value) }
}
[IO.File]::WriteAllText($EnvFile, (($out -join "`r`n") + "`r`n"), (New-Object Text.UTF8Encoding($false)))

"`n[ok] .env перезаписан. Бэкап: " + $backup
"ключей на выходе: " + ((Get-Content $EnvFile | Where-Object { $_ -match '^\s*[A-Za-z0-9_]+\s*=' }).Count) + " (было " + $entries.Count + ")"
