# audit_project.ps1 — воспроизводимый аудит проекта XiaoZhi-PC (P-аудит 15.12.2026)
# Назначение: собрать ФАКТЫ (не мнения) по 6 блокам и сохранить в workspace\audit_<дата>.json
# Запуск: .\tools\audit_project.ps1   [-Quiet]
# Совместимость: PowerShell 5.1 и 7.x

param([switch]$Quiet)

$ErrorActionPreference = "Continue"
$ROOT = "C:\XiaoZhi-PC"
$EXCL = '\\venv\\|\\\.git\\|xiaozhi-esp32|\\backups\\|\\netlify\\'
$stamp = Get-Date -Format 'yyyy-MM-dd'
$res = [ordered]@{
    generated = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
    host      = $env:COMPUTERNAME
    blocks    = [ordered]@{}
}

function Log($m) { if (-not $Quiet) { Write-Host $m } }

function FileList([string[]]$masks) {
    Get-ChildItem -Path $ROOT -Recurse -File -Include $masks -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -notmatch $EXCL }
}
. "$PSScriptRoot\_common.ps1"  # общие хелперы (P2.20) вместо локальной копии Rel

Log "=== 1. БЕЗОПАСНОСТЬ ==="
$sec = [ordered]@{}
$pats = [ordered]@{
    'telegram_bot_token' = 'bot[0-9]{6,}:[A-Za-z0-9_-]{20,}'
    'proxyapi_key'       = 'sk-[A-Za-z0-9]{20,}'
    'cloudflare_key'     = 'cfut_[A-Za-z0-9_-]{20,}'
    'jwt'                = 'eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}'
    'assignment_secret'  = '(?i)(api_key|api_secret|password|token)\s*[:=]\s*["'']?[A-Za-z0-9_\-]{16,}'
}
$scan = FileList @('*.py', '*.ps1', '*.md', '*.json', '*.yaml', '*.yml', '*.txt', '*.log', '*.jsonl', '.env*')
$hits = @()
foreach ($k in $pats.Keys) {
    foreach ($f in $scan) {
        $m = Select-String -Path $f.FullName -Pattern $pats[$k] -AllMatches -ErrorAction SilentlyContinue
        if ($m) {
            $isEnv = $f.Name -like '.env*'
            foreach ($x in $m) {
                $hits += [pscustomobject]@{ kind = $k; file = (Rel $f.FullName); line = $x.LineNumber; is_env = $isEnv }
            }
        }
    }
}
# .env — ожидаемо (секреты там и должны быть); отделяем «протечки»
$leaks = @($hits | Where-Object { -not $_.is_env })
$sec.hits_total = $hits.Count
$sec.hits_in_env = @($hits | Where-Object { $_.is_env }).Count
$sec.leaks = $leaks | Select-Object -First 40
$sec.leaks_count = $leaks.Count
Log ("  совпадений: " + $hits.Count + " (в .env: " + $sec.hits_in_env + "), ПРОТЕЧЕК вне .env: " + $leaks.Count)

# git: что реально под контролем версий
$tracked = @(git -C $ROOT ls-files 2>$null)
$sec.git_files_total = $tracked.Count
$sec.git_secret_files = @($tracked | Where-Object { $_ -match '(^|/)(\.env$|vault\.dpapi|ha-config/|firmware-backup/|vpn-config/|backups/)' })
Log ("  в git: " + $tracked.Count + " файлов; подозрительных секретных: " + $sec.git_secret_files.Count)

# слушающие порты: наружу (0.0.0.0) или только локально
$net = @(netstat -ano -p tcp 2>$null | Select-String 'LISTENING')
$sec.listen_any = @($net | ForEach-Object { $_.Line } | ForEach-Object { ($_ -split '\s+') | Where-Object { $_ -match ':' } } |
    Where-Object { $_ -match '^0\.0\.0\.0:|^\[::\]:' } | ForEach-Object { ($_ -replace '.*:', '') } | Sort-Object -Unique)
$sec.listen_local = @($net | ForEach-Object { $_.Line } | ForEach-Object { ($_ -split '\s+') | Where-Object { $_ -match '^127\.0\.0\.1:' } } |
    ForEach-Object { ($_ -replace '.*:', '') } | Sort-Object -Unique)
Log ("  наружу (0.0.0.0/::): " + ($sec.listen_any -join ', ') + " | локально: " + ($sec.listen_local -join ', '))

# redline_guard
$rg = Join-Path $ROOT 'core\redline_guard.py'
if (Test-Path $rg) {
    $t = Get-Content $rg -Raw
    $sec.redline_paths = ([regex]::Matches($t, '"[A-Za-z]:\\\\[^"]+"')).Count
    $sec.redline_lines = (Get-Content $rg).Count
    $sec.redline_max_risk = ([regex]::Matches($t, '(?i)risk\s*[:=]\s*["'']?(max|critical|high)')).Count
}
$res.blocks.security = $sec

Log "=== 2. ДАННЫЕ И РАЗМЕР ==="
$data = [ordered]@{}
$all = Get-ChildItem -Path $ROOT -Recurse -File -ErrorAction SilentlyContinue |
    Where-Object { $_.FullName -notmatch '\\venv\\|\\\.git\\' }
$data.files_total = $all.Count
$data.mb_total = [math]::Round((($all | Measure-Object Length -Sum).Sum) / 1MB, 1)
$data.top_files = @($all | Sort-Object Length -Descending | Select-Object -First 15 |
    ForEach-Object { [pscustomobject]@{ mb = [math]::Round($_.Length / 1MB, 2); path = (Rel $_.FullName) } })
$data.dirs_mb = [ordered]@{}
foreach ($d in 'logs', 'workspace', 'backups', 'ha-config', 'firmware-backup', 'docs', 'tools') {
    $p = Join-Path $ROOT $d
    if (Test-Path $p) {
        $s = (Get-ChildItem $p -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
        $data.dirs_mb[$d] = [math]::Round($s / 1MB, 1)
    }
}
$data.disk_free_gb = [math]::Round((Get-PSDrive C).Free / 1GB, 1)
# HA recorder / БД
$haCfg = Join-Path $ROOT 'ha-config\configuration.yaml'
if (Test-Path $haCfg) {
    $rec = Select-String -Path $haCfg -Pattern 'recorder|purge_keep_days' -ErrorAction SilentlyContinue
    $data.ha_recorder = @($rec | ForEach-Object { $_.Line.Trim() } | Select-Object -First 5)
}
# дампы и ротированные логи
$data.dumps = @(Get-ChildItem (Join-Path $ROOT 'workspace\dumps') -File -ErrorAction SilentlyContinue |
    ForEach-Object { [pscustomobject]@{ mb = [math]::Round($_.Length / 1MB, 2); name = $_.Name; age_days = [int]((Get-Date) - $_.LastWriteTime).TotalDays } })
$data.rotated_logs = @(Get-ChildItem (Join-Path $ROOT 'logs') -File -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -match '\.\d+$' } |
    ForEach-Object { [pscustomobject]@{ mb = [math]::Round($_.Length / 1MB, 2); name = $_.Name } })
# бэкапы: целостность последнего ZIP
$bk = Get-ChildItem (Join-Path $ROOT 'backups') -Filter '*.zip' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending
$data.backups = [ordered]@{ count = @($bk).Count; newest = $(if ($bk) { $bk[0].Name } else { '' }); newest_mb = $(if ($bk) { [math]::Round($bk[0].Length / 1MB, 1) } else { 0 }) }
if ($bk) {
    try {
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $z = [IO.Compression.ZipFile]::OpenRead($bk[0].FullName)
        $data.backups.newest_entries = $z.Entries.Count
        $z.Dispose()
        $data.backups.newest_ok = $true
    }
    catch { $data.backups.newest_ok = $false; $data.backups.error = $_.Exception.Message }
}
$res.blocks.data = $data

Log "=== 3. КОД ==="
$code = [ordered]@{}
$mods = Get-ChildItem $ROOT -File -Filter '*.py' -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -notmatch '^(patch_|_)' }
$code.modules = @($mods | ForEach-Object {
        $c = Get-Content $_.FullName
        [pscustomobject]@{
            file = $_.Name; lines = $c.Count
            defs = @($c | Select-String '^\s*(async\s+)?def ').Count
            tools = @($c | Select-String '@mcp\.tool').Count
            todos = @($c | Select-String 'TODO|FIXME|XXX|HACK').Count
        }
    })
$code.tools_scripts = (Get-ChildItem (Join-Path $ROOT 'tools') -File -Filter '*.py' -ErrorAction SilentlyContinue).Count
$code.tests_files = (Get-ChildItem (Join-Path $ROOT 'tests') -File -Filter '*.py' -ErrorAction SilentlyContinue).Count
$testRun = & (Join-Path $ROOT 'venv\Scripts\python.exe') -m pytest (Join-Path $ROOT 'tests') -q --no-header 2>&1
$code.pytest_tail = @($testRun | Select-Object -Last 2)
# ruff: линт (не только F821/E9)
$ruff = & (Join-Path $ROOT 'venv\Scripts\ruff.exe') check $ROOT --exclude xiaozhi-esp32,venv,backups,archive,workspace,netlify --output-format concise 2>&1
$code.ruff_total = @($ruff | Where-Object { $_ -match ':\d+:\d+:' }).Count
$code.ruff_top = @($ruff | Where-Object { $_ -match ':\d+:\d+:' } | ForEach-Object { ($_ -split '\s+')[-1] } |
    Group-Object | Sort-Object Count -Descending | Select-Object -First 8 |
    ForEach-Object { "$($_.Name) x$($_.Count)" })
# except: pass (P2.9 — должен быть 0)
$glotki = @($mods | ForEach-Object { Select-String -Path $_.FullName -Pattern 'except[^:]*:\s*$' -Context 0, 1 } |
    Where-Object { $_.Context.PostContext -match '^\s*pass\s*$' })
$code.bare_pass = $glotki.Count
# зависимости: импорты, которых нет в requirements.txt
$req = Get-Content (Join-Path $ROOT 'requirements.txt') -ErrorAction SilentlyContinue
$reqNames = @($req | Where-Object { $_ -match '^[A-Za-z]' } | ForEach-Object { ($_ -split '==')[0].ToLower() })
$imports = @($mods | ForEach-Object { Select-String -Path $_.FullName -Pattern '^\s*(import|from)\s+([a-zA-Z_][a-zA-Z0-9_]*)' -AllMatches } |
    ForEach-Object { $_.Matches } | ForEach-Object { $_.Groups[2].Value.ToLower() } | Sort-Object -Unique)
$code.imports_not_pinned = @($imports | Where-Object { $_ -notin $reqNames -and $_ -notin @('os', 'sys', 'json', 'time', 'pathlib', 'subprocess', 're', 'base64', 'datetime', 'logging', 'asyncio', 'typing', 'collections', 'shutil', 'socket', 'threading', 'tempfile', 'functools', 'itertools', 'math', 'random', 'traceback', 'urllib', 'hashlib', 'sqlite3', 'glob', 'io', 'csv', 'platform', 'ctypes', 'uuid', 'textwrap', 'difflib', 'enum', 'dataclasses', 'contextlib', 'warnings', 'signal', 'struct', 'copy', 'abc', 'importlib', 'inspect', 'operator', 'string', 'secrets', 'stat', 'zipfile', 'argparse', 'getpass', 'concurrent', 'multiprocessing', 'queue', 'http', 'email', 'mimetypes', 'pydantic_settings') })
$res.blocks.code = $code

Log "=== 4. РАНТАЙМ ==="
$rt = [ordered]@{}
$procs = @(Get-Process python, pythonw -ErrorAction SilentlyContinue)
$rt.python_procs = $procs.Count
$rt.expected_singletons = [ordered]@{
    bridge_watchdog = @(Get-CimInstance Win32_Process -Filter "Name like '%python%'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match 'bridge_watchdog' }).Count
    mcp_pipe        = @(Get-CimInstance Win32_Process -Filter "Name like '%python%'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match 'mcp_pipe' }).Count
    pc_agent        = @(Get-CimInstance Win32_Process -Filter "Name like '%python%'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match 'pc_agent' }).Count
    esp32_logger    = @(Get-CimInstance Win32_Process -Filter "Name like '%python%'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match 'esp32_serial_logger' }).Count
    ntfy_inbox      = @(Get-CimInstance Win32_Process -Filter "Name like '%python%'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match 'ntfy_inbox_listener' }).Count
}
$rt.ports = @($net | ForEach-Object { $_.Line } | ForEach-Object { ($_ -split '\s+') | Where-Object { $_ -match ':(\d+)$' } } |
    ForEach-Object { [int]($_ -replace '.*:', '') } | Where-Object { $_ -in 8090, 8010, 8123, 8787, 11434, 8091, 8765 } | Sort-Object -Unique)
try { $rt.docker = @(docker ps --format '{{.Names}}|{{.Status}}' 2>$null) } catch { $rt.docker = @('docker недоступен') }
$wd = Join-Path $ROOT 'logs\bridge_watchdog.log'
if (Test-Path $wd) {
    $tail = Get-Content $wd -Tail 500 -ErrorAction SilentlyContinue
    $rt.watchdog_pulse_fail_500 = @($tail | Select-String 'Пульс не ушёл').Count
}
$live = Join-Path $ROOT 'logs\esp32_live.log'
if (Test-Path $live) {
    $rt.esp32_last = @(Get-Content $live -Tail 40 -ErrorAction SilentlyContinue | Select-String 'free SRAM|Battery|State:' |
        Select-Object -Last 3 | ForEach-Object { $_.Line.Trim().Substring(0, [Math]::Min(120, $_.Line.Trim().Length)) })
}
$res.blocks.runtime = $rt

$out = Join-Path $ROOT ("workspace\audit_" + $stamp + ".json")
$json = $res | ConvertTo-Json -Depth 8
[IO.File]::WriteAllText($out, $json, (New-Object Text.UTF8Encoding($false)))
Log ""
Log "=== ИТОГ ==="
Log ("  безопасность: протечек вне .env = " + $sec.leaks_count + "; наружу портов = " + $sec.listen_any.Count)
Log ("  данные: " + $data.files_total + " файлов, " + $data.mb_total + " МБ; диск свободно " + $data.disk_free_gb + " ГБ")
Log ("  код: " + $code.modules.Count + " модулей; ruff = " + $code.ruff_total + " замечаний; bare pass = " + $code.bare_pass)
Log ("  рантайм: python-процессов " + $rt.python_procs + "; docker: " + ($rt.docker -join ' | '))
Log ("  сохранено: " + (Rel $out))
