<#
gen_project_map.ps1 — карта проекта и данные аудита структуры (факты, без ручного ввода).

Запуск:
  pwsh -File tools\gen_project_map.ps1            # сгенерировать docs\PROJECT_MAP.md + workspace\project_map.json
  pwsh -File tools\gen_project_map.ps1 -Check     # только проверить, ненулевой код возврата при находках

Роль файла определяется по фактам:
  * точка входа  — есть `if __name__ == "__main__"`, никто не импортирует;
  * модуль       — импортируется/вызывается другими;
  * одноразовый  — имя вида patch_<дата>_* / *_<дата>.py;
  * прочее       — конфиг, документ, ресурс.

Проверяется также: в git ли файл, упомянут ли в документации, мусор (.bak/.tmp/.zip вне backups),
дубликаты по хэшу, объём бэкапов и логов.
#>
param([switch]$Check)

$ErrorActionPreference = "Stop"
$ROOT = "C:\XiaoZhi-PC"
$SKIP_DIRS = @("venv", "xiaozhi-esp32", "node_modules", ".git", "backups", "logs", "workspace", ".netlify", "__pycache__", ".vscode", "firmware-backup", "vpn-config", "ha-config")
$TEXT_EXT = @(".py", ".ps1", ".md", ".yml", ".yaml", ".json", ".toml", ".cfg", ".ini", ".txt", ".sh", ".mjs")

. "$PSScriptRoot\_common.ps1"  # общие хелперы (P2.20): Rel/Step/Ok/Warn — без локальных копий

# --- 1. файлы в области видимости ---
$all = Get-ChildItem $ROOT -Recurse -File -Force -ErrorAction SilentlyContinue | Where-Object {
    $rel = Rel $_.FullName
    -not ($SKIP_DIRS | Where-Object { $rel -like "$_\*" -or $rel -like "*\$_\*" })
}
$py = $all | Where-Object { $_.Extension -eq ".py" }
$GENERATED_DOCS = @("PROJECT_MAP.md", "FACTS_GENERATED.md")
$text = $all | Where-Object { $TEXT_EXT -contains $_.Extension -and $GENERATED_DOCS -notcontains $_.Name }

# --- 2. индекс упоминаний (один проход по текстовым файлам) ---
$names = ($py | ForEach-Object { $_.BaseName }) | Sort-Object -Unique
$pattern = ($names | ForEach-Object { [regex]::Escape($_) }) -join "|"
$refs = @{}
if ($pattern) {
    $hits = Select-String -Path $text.FullName -Pattern $pattern -ErrorAction SilentlyContinue
    foreach ($h in $hits) {
        $rel = Rel $h.Path
        foreach ($m in [regex]::Matches($h.Line, $pattern)) {
            $key = $m.Value
            if (-not $refs.ContainsKey($key)) { $refs[$key] = New-Object System.Collections.Generic.HashSet[string] }
            [void]$refs[$key].Add($rel)
        }
    }
}

# --- 3. git ---
$tracked = @{}
foreach ($f in (git -C $ROOT ls-files)) { $tracked[$f -replace "/", "\"] = $true }

# --- 4. карточки файлов ---
$rows = foreach ($f in ($all | Sort-Object FullName)) {
    $rel = Rel $f.FullName
    $isPy = $f.Extension -eq ".py"
    $lines = 0
    if ($isPy -or $TEXT_EXT -contains $f.Extension) {
        try { $lines = (Get-Content $f.FullName -ErrorAction SilentlyContinue | Measure-Object).Count } catch { $lines = 0 }
    }
    $body = ""
    if ($isPy) { try { $body = [IO.File]::ReadAllText($f.FullName) } catch { $body = "" } }

    $users = @()
    if ($refs.ContainsKey($f.BaseName)) {
        $users = @($refs[$f.BaseName] | Where-Object { $_ -ne $rel -and $_ -like "*.py" })
    }
    $docMentions = 0
    if ($refs.ContainsKey($f.BaseName)) {
        $docMentions = @($refs[$f.BaseName] | Where-Object { $_ -like "*.md" }).Count
    }

    $role = "прочее"
    $isTest = ($rel -like "tests\*") -or ($f.BaseName -like "test_*")
    $isToolDir = $rel -like "tools\*"
    if ($isTest) { $role = "тест" }
    elseif ($isPy) {
        $hasMain = $body -match '__name__\s*==\s*["'']__main__["'']'
        $oneShot = $f.BaseName -match "^patch_" -or $f.BaseName -match "\d{4}[-_]\d{2}[-_]\d{2}"
        if ($oneShot) { $role = "одноразовый" }
        elseif ($users.Count -gt 0) { $role = "модуль (импортируется)" }
        elseif ($hasMain) { $role = "точка входа" }
        elseif ($isToolDir) { $role = "инструмент (запускается вручную)" }
        else { $role = "модуль?" }
    } elseif ($f.Extension -eq ".md") { $role = "документ" }
    elseif ($f.Extension -in @(".ps1")) { $role = "скрипт" }
    elseif ($f.Extension -in @(".yml", ".yaml", ".toml", ".cfg", ".ini", ".json")) { $role = "конфиг" }
    elseif ($f.Extension -in @(".dpapi", ".cloud")) { $role = "секрет" }

    [pscustomobject]@{
        Путь      = $rel
        Роль      = $role
        Строк     = $lines
        КБ        = [math]::Round($f.Length / 1KB, 1)
        Используют = ($users.Count)
        Вдоках    = $docMentions
        Вgit      = $tracked.ContainsKey($rel)
    }
}

# --- 5. мусор, дубликаты, объёмы ---
$junk = $all | Where-Object { $_.Extension -in @(".bak", ".old", ".tmp", ".zip", ".dmp", ".log") } | ForEach-Object { Rel $_.FullName }
$dups = $all | Where-Object { $_.Length -gt 0 } | Group-Object { (Get-FileHash $_.FullName -Algorithm SHA256).Hash } |
    Where-Object { $_.Count -gt 1 } | ForEach-Object { @($_.Group | ForEach-Object { Rel $_.FullName }) }
$bak = Get-ChildItem "$ROOT\backups" -Recurse -File -ErrorAction SilentlyContinue
$lg = Get-ChildItem "$ROOT\logs" -File -ErrorAction SilentlyContinue

$entry = @($rows | Where-Object { $_.Роль -eq "точка входа" })
$mods = @($rows | Where-Object { $_.Роль -eq "модуль (импортируется)" })
$once = @($rows | Where-Object { $_.Роль -eq "одноразовый" })
$orphan = @($rows | Where-Object { $_.Роль -eq "модуль?" })
$undoc = @($rows | Where-Object { $_.Путь -like "*.py" -and $_.Вдоках -eq 0 -and $_.Роль -ne "одноразовый" })

"=== КАРТА ПРОЕКТА ($(Get-Date -Format 'yyyy-MM-dd HH:mm')) ==="
"файлов в области видимости: $($all.Count) | .py: $($py.Count)"
"точки входа: $($entry.Count) | модули: $($mods.Count) | одноразовые: $($once.Count)"
".py без упоминания в доках: $($undoc.Count) | .py без ссылок и без main: $($orphan.Count)"
"мусор вне backups (.bak/.tmp/.zip/.log): $($junk.Count)"
"дубликаты по хэшу: $(@($dups).Count) групп"
"backups: $($bak.Count) файлов, $([math]::Round(($bak | Measure-Object Length -Sum).Sum / 1MB, 1)) МБ | логи: $($lg.Count) файлов, $([math]::Round(($lg | Measure-Object Length -Sum).Sum / 1MB, 1)) МБ"
$undoc | ForEach-Object { "  без доки: $($_.Путь)" }
$orphan | ForEach-Object { "  сирота:   $($_.Путь)" }
$junk | ForEach-Object { "  мусор:    $_" }

if ($Check) {
    $bad = $undoc.Count + $orphan.Count + $junk.Count
    if ($bad -gt 0) { Write-Host "[structure] ❌ находок: $bad (см. выше)"; exit 1 }
    Write-Host "[structure] ✅ структура в порядке"
    exit 0
}

# --- 6. отчёт ---
$md = New-Object System.Collections.ArrayList
[void]$md.Add("# Карта проекта (сгенерировано)")
[void]$md.Add("")
[void]$md.Add("> Статус: 🟢 генерируется автоматически · Обновлено: $(Get-Date -Format 'yyyy-MM-dd HH:mm')")
[void]$md.Add("> Источник: ``tools/gen_project_map.ps1`` от $(Get-Date -Format 'yyyy-MM-dd HH:mm'). Руками не править — править инструмент.")
[void]$md.Add("> Файлов в области видимости: **$($all.Count)** (``.py``: $($py.Count)). Точки входа: $($entry.Count), модули: $($mods.Count), одноразовые: $($once.Count).")
[void]$md.Add("")
foreach ($g in @("точка входа", "модуль (импортируется)", "модуль?", "инструмент (запускается вручную)", "одноразовый", "тест", "скрипт", "документ", "конфиг", "секрет", "прочее")) {
    $grp = @($rows | Where-Object { $_.Роль -eq $g })
    if (-not $grp) { continue }
    [void]$md.Add("## $g ($($grp.Count))")
    [void]$md.Add("")
    [void]$md.Add("| Файл | Строк | Используют | В доках | В git |")
    [void]$md.Add("|---|---:|---:|---:|:--:|")
    foreach ($r in ($grp | Sort-Object Путь)) {
        [void]$md.Add("| ``$($r.Путь)`` | $($r.Строк) | $($r.Используют) | $($r.Вдоках) | $(if ($r.Вgit) { '✓' } else { '—' }) |")
    }
    [void]$md.Add("")
}
if (@($junk).Count) {
    [void]$md.Add("## Мусор-кандидаты ($(@($junk).Count))")
    [void]$md.Add("")
    $junk | ForEach-Object { [void]$md.Add("- ``$_``") }
    [void]$md.Add("")
}
$json = [pscustomobject]@{
    generated = (Get-Date -Format "o")
    counts    = [pscustomobject]@{ files = $all.Count; py = $py.Count; entry = $entry.Count; modules = $mods.Count; oneShot = $once.Count; undoc = $undoc.Count; orphan = $orphan.Count; junk = @($junk).Count; dupGroups = @($dups).Count }
    rows      = $rows
    junk      = $junk
    duplicates = $dups
}
[IO.File]::WriteAllText("$ROOT\docs\PROJECT_MAP.md", ($md -join "`r`n") + "`r`n", (New-Object Text.UTF8Encoding($false)))
[IO.File]::WriteAllText("$ROOT\workspace\project_map.json", ($json | ConvertTo-Json -Depth 4), (New-Object Text.UTF8Encoding($false)))
"написано: docs\PROJECT_MAP.md, workspace\project_map.json"
