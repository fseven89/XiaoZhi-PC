# tools/rotate_ainotes.ps1 — ротация сессионных блоков AI_NOTES.md -> AI_NOTES_ARCHIVE.md
# По умолчанию DRY-RUN (только план). Запись: -Apply
param([int]$Keep = 5, [switch]$Apply)
$ErrorActionPreference = 'Stop'
$root  = Split-Path -Parent $PSScriptRoot
$notes = Join-Path $root 'docs\AI_NOTES.md'
$arch  = Join-Path $root 'docs\archive\AI_NOTES_ARCHIVE.md'
$raw   = [IO.File]::ReadAllText($notes)
$nl    = if ($raw.Contains("`r`n")) { "`r`n" } else { "`n" }
$lines = [regex]::Split($raw, "`r?`n")

$idx = for ($i=0; $i -lt $lines.Count; $i++) { if ($lines[$i] -match '^## ') { $i } }
if (-not $idx) { Write-Host '[rotate] нет заголовков ## — нечего делать'; exit 0 }
$preamble = if ($idx.Count -gt 0) { $lines[0..($idx[0]-1)] } else { $lines }
$blocks = foreach ($b in 0..($idx.Count-1)) {
    $st = $idx[$b]; $en = if ($b -lt $idx.Count-1) { $idx[$b+1]-1 } else { $lines.Count-1 }
    [pscustomobject]@{ Head=$lines[$st]; Body=$lines[$st..$en] }
}
function Get-DateKey($h) {
    if ($h -match '(\d{1,2})\.(\d{1,2})\.(\d{4})') { try { return [datetime]::new([int]$Matches[3],[int]$Matches[2],[int]$Matches[1]) } catch { return [datetime]::MinValue } }
    return [datetime]::MinValue
}
$sessions = @($blocks | Where-Object { $_.Head -match '^##\s+(✅\s*Итог|💭)' })
foreach ($sess in $sessions) { $sess | Add-Member -NotePropertyName Date -NotePropertyValue (Get-DateKey $sess.Head) -Force }
$keepDates = @($sessions | Sort-Object Date -Descending | Select-Object -ExpandProperty Date -Unique | Select-Object -First $Keep)
$toMove = @($sessions | Where-Object { $keepDates -notcontains $_.Date })

Write-Host ("[rotate] сессий всего: {0}, оставляем дат: {1} ({2}), к переносу: {3}" -f $sessions.Count, $keepDates.Count, (($keepDates | ForEach-Object { $_.ToString('dd.MM.yyyy') }) -join ', '), $toMove.Count)
$toMove | ForEach-Object { Write-Host ("   -> {0}" -f $_.Head) }
if (-not $Apply) { Write-Host '[rotate] DRY-RUN. Запусти с -Apply для записи.'; exit 0 }
if ($toMove.Count -eq 0) { Write-Host '[rotate] нечего переносить.'; exit 0 }

$moveSet = @{}
foreach ($m in $toMove) { $moveSet[$m.Head] = $true }
$kept = foreach ($bl in $blocks) { if ($moveSet.ContainsKey($bl.Head)) { continue } ; $bl.Body }
$out = @($preamble) + @($kept)
[IO.File]::WriteAllText($notes, ($out -join $nl) + $nl, (New-Object Text.UTF8Encoding($false)))

$archRaw = if (Test-Path $arch) { [IO.File]::ReadAllText($arch) } else { "# AI_NOTES — архив сессий`r`n`r`n> Статус: 📦 архив · Обновлено: $((Get-Date).ToString('yyyy-MM-dd'))`r`n`r`n" }
$archRaw = $archRaw.TrimEnd() + $nl + $nl + "## 📦 Архив (перенесено rotate_ainotes.ps1 $(Get-Date -Format 'yyyy-MM-dd'))" + $nl
foreach ($m in $toMove) { $archRaw += $nl + ($m.Body -join $nl) + $nl }
[IO.File]::WriteAllText($arch, $archRaw, (New-Object Text.UTF8Encoding($false)))
Write-Host ("[rotate] APPLIED: перенесено блоков: {0}" -f $toMove.Count)