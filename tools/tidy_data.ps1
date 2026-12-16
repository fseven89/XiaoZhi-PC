<#
tidy_data.ps1 — политика для данных проекта: бэкапы и логи.

По умолчанию — ТОЛЬКО ОТЧЁТ (dry-run). С -Apply выполняет:
  * backups\: файлы старше -Days (по умолчанию 30)
      - уже .zip  -> переносятся в backups\archive\ (без перепаковки);
      - остальные -> добавляются в backups\archive\<YYYY-MM>.zip,
        оригинал удаляется ТОЛЬКО после проверки, что запись есть в архиве;
  * logs\: ротационные архивы (*.log.N, *.log.NN) старше -Days — удаляются,
    активные логи (*.log без номера) не трогаются.

Политика (16.12.2026): 30 дней в открытом виде, старше — месячные архивы.
Запуск:  pwsh -File tools\tidy_data.ps1 [-Days 30] [-Apply]
#>
param(
    [int]$Days = 30,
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
$old = @(Get-ChildItem $backups -File -Recurse -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -lt $cut -and $_.FullName -notlike "$archive\*" })
$oldZip = @($old | Where-Object { $_.Extension -eq ".zip" })
$oldPlain = @($old | Where-Object { $_.Extension -ne ".zip" })

"=== БЭКАПЫ (порог: старше $Days дней, до $($cut.ToString('yyyy-MM-dd'))) ==="
"всего файлов: $((Get-ChildItem $backups -File -Recurse).Count), $((Size-MB (Get-ChildItem $backups -File -Recurse)) ) МБ"
"старше порога: $($old.Count) ($((Size-MB $old)) МБ) — из них .zip: $($oldZip.Count), прочих: $($oldPlain.Count)"
"план: .zip -> $archive ; остальные -> месячные архивы там же, оригиналы удаляются после проверки"

# --- логи ---
$logOld = @(Get-ChildItem $logs -File -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -match "\.log\.\d+$" -and $_.LastWriteTime -lt $cut })
"=== ЛОГИ ==="
"ротационных архивов старше порога: $($logOld.Count) ($((Size-MB $logOld)) МБ)"
$logOld | ForEach-Object { "   под нож: $($_.Name) — $([math]::Round($_.Length/1MB,1)) МБ, $($_.LastWriteTime.ToString('yyyy-MM-dd'))" }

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
