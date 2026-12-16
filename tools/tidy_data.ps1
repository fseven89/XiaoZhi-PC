<#
tidy_data.ps1 — политика для данных проекта: бэкапы и логи.

По умолчанию — ТОЛЬКО ОТЧЁТ (dry-run). С -Apply выполняет:
  * backups\: файлы старше -Days (по умолчанию 30)
      - уже .zip  -> переносятся в backups\archive\ (без перепаковки);
      - остальные -> добавляются в backups\archive\<YYYY-MM>.zip,
        оригинал удаляется ТОЛЬКО после проверки, что запись есть в архиве;
  * logs\: ротационные архивы (*.log.N, *.log.NN) старше -Days — удаляются,
    активные логи (*.log без номера) не трогаются.

Политика (16.12.2026):
  * автобэкапы `backup_*_pre_*.zip` — ЖИВЫХ НЕ БОЛЕЕ 5 (канон: DEV_RULES правило 5),
    лишние уходят в месячный архив и удаляются из `backups\`;
  * прочие файлы бэкапов — 30 дней в открытом виде, старше — в месячные архивы;
  * ротационные логи `*.log.N` старше 30 дней — удаляются.
Удаление оригинала — только после проверки, что запись есть в архиве.
Запуск:  pwsh -File tools\tidy_data.ps1 [-Days 30] [-KeepAutobackups 5] [-Apply]
#>
param(
    [int]$Days = 30,
    [int]$KeepAutobackups = 5,
    [switch]$Apply,
    [string]$Root = "C:\XiaoZhi-PC"
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.IO.Compression.FileSystem

$backups = Join-Path $Root "backups"
$archive = Join-Path $backups "archive"
$logs = Join-Path $Root "logs"
$cut = (Get-Date).AddDays(-$Days)

function Size-MB($items) { return [math]::Round((($items | Measure-Object Length -Sum).Sum) / 1MB, 1) }

# --- бэкапы ---
$live = @(Get-ChildItem $backups -File -Recurse -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notlike "$archive\*" })
# канон (DEV_RULES правило 5): живых автобэкапов — не более $KeepAutobackups
$autoAll = @($live | Where-Object { $_.Name -match '^backup_.*pre_.*\.zip$' } | Sort-Object LastWriteTime -Descending)
$autoOld = @($autoAll | Select-Object -Skip $KeepAutobackups)
$overdue = @($live | Where-Object { $_.LastWriteTime -lt $cut })
$old = @($overdue + $autoOld | Sort-Object FullName -Unique)
$oldZip = @($old | Where-Object { $_.Extension -eq ".zip" })
$oldPlain = @($old | Where-Object { $_.Extension -ne ".zip" })

"=== БЭКАПЫ (старше $Days дней, до $($cut.ToString('yyyy-MM-dd')); живых автобэкапов держим $KeepAutobackups) ==="
"всего файлов: $($live.Count), $((Size-MB $live) ) МБ | автобэкапов: $($autoAll.Count), лишних: $($autoOld.Count)"
"к обработке: $($old.Count) ($((Size-MB $old)) МБ) — .zip: $($oldZip.Count), прочих: $($oldPlain.Count)"
"план: .zip -> $archive ; остальные -> месячные архивы там же, оригиналы удаляются после проверки"

# --- логи ---
$logOld = @(Get-ChildItem $logs -File -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -match "\.log\.\d+$" -and $_.LastWriteTime -lt $cut })
# канон (DEV_RULES правило 18): 5 МБ на файл, 3 архива (.1/.2/.3)
$logBig = @(Get-ChildItem -Path (Join-Path $logs '*.log'), (Join-Path $logs '*.jsonl') -File -ErrorAction SilentlyContinue |
    Where-Object { $_.Length -gt 5MB })
"=== ЛОГИ ==="
"ротационных архивов старше порога: $($logOld.Count) ($((Size-MB $logOld)) МБ)"
$logOld | ForEach-Object { "   под нож: $($_.Name) — $([math]::Round($_.Length/1MB,1)) МБ, $($_.LastWriteTime.ToString('yyyy-MM-dd'))" }
"нарушают норму 5 МБ (правило 18): $($logBig.Count)"
$logBig | ForEach-Object { "   ВЕЛИК: $($_.Name) — $([math]::Round($_.Length/1MB,1)) МБ (норма — 5 МБ, 3 архива)" }

if (-not $Apply) {
    "`nЭто отчёт. Применить: pwsh -File tools\tidy_data.ps1 -Apply"
    exit 0
}

# --- применение ---
New-Item -ItemType Directory -Force -Path $archive | Out-Null
$moved = $archived = $removed = 0

foreach ($f in $oldZip) {
    $rel = $f.FullName.Substring($backups.Length + 1) -replace "[\\/]", "_"
    Move-Item $f.FullName (Join-Path $archive $rel) -Force
    $moved++
}

$byMonth = $oldPlain | Group-Object { $_.LastWriteTime.ToString("yyyy-MM") }
foreach ($g in $byMonth) {
    $zipPath = Join-Path $archive ("$($g.Name).zip")
    if (-not (Test-Path $zipPath)) {
        $empty = [IO.Compression.ZipFile]::Open($zipPath, "Create")  # пустой архив, добавляем только старое
        $empty.Dispose()
    }
    $zip = [IO.Compression.ZipFile]::Open($zipPath, "Update")
    try {
        $names = @($zip.Entries | ForEach-Object { $_.FullName })
        foreach ($f in $g.Group) {
            $rel = $f.FullName.Substring($backups.Length + 1).Replace("\", "/")
            if ($names -contains $rel) { $archived++; continue }
            $entry = $zip.CreateEntry($rel)
            $out = $entry.Open()
            try {
                $in = [IO.File]::OpenRead($f.FullName)
                try { $in.CopyTo($out) } finally { $in.Dispose() }
            } finally { $out.Dispose() }
            $archived++
        }
    } finally { $zip.Dispose() }
    # проверка перед удалением
    $zip = [IO.Compression.ZipFile]::OpenRead($zipPath)
    try {
        $names = @($zip.Entries | ForEach-Object { $_.FullName })
        foreach ($f in $g.Group) {
            $rel = $f.FullName.Substring($backups.Length + 1).Replace("\", "/")
            if ($names -notcontains $rel) { throw "нет в архиве: $rel — удаление отменено" }
            Remove-Item $f.FullName -Force
            $removed++
        }
    } finally { $zip.Dispose() }
}

$logRemoved = 0
foreach ($f in $logOld) { Remove-Item $f.FullName -Force; $logRemoved++ }

"`n[ok] перенесено .zip: $moved, упаковано: $archived, удалено оригиналов: $removed, удалено логов: $logRemoved"
"backups теперь: $((Get-ChildItem $backups -File).Count) файлов, $((Size-MB (Get-ChildItem $backups -File)) ) МБ (+ archive: $((Get-ChildItem $archive -File -ErrorAction SilentlyContinue | Measure-Object).Count) архивов)"
