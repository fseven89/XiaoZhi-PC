# lint_docs.ps1 — автопроверка документации XiaoZhi-PC по DOC_STANDARD.md
# Проверяет: битые внутренние ссылки, даты не по ISO, отсутствие блока Статус, противоречия между файлами.
# Запуск: powershell -NoProfile -ExecutionPolicy Bypass -File tools\lint_docs.ps1
# Выход: код 0 = ок, 1 = есть нарушения.

$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$issues = New-Object System.Collections.Generic.List[string]
$warnings = New-Object System.Collections.Generic.List[string]
# Сканируем ТОЛЬКО собственную документацию: корень + docs/. Исключаем venv, xiaozhi-esp32 (клон), .git, archive, backups, node_modules.
$exclude = '\\venv\\|\\xiaozhi-esp32\\|\\.git\\|\\archive\\|\\backups\\|\\node_modules\\|\\.ollama\\|\\.pytest_cache\\|\\workspace\\'
$mdFiles = Get-ChildItem -Path $root -Recurse -Filter '*.md' -File | Where-Object { $_.FullName -notmatch $exclude }

function Add-Issue($msg) { $script:issues.Add($msg) }
function Add-Warning($msg) { $script:warnings.Add($msg) }

# --- 1. Каждый файл: блок Статус в начале ---
foreach ($f in $mdFiles) {
    $head = Get-Content $f.FullName -TotalCount 15 -Encoding UTF8 -ErrorAction SilentlyContinue | Out-String
    if ($head -notmatch 'Статус:') {
        Add-Issue("НЕТ СТАТУСА: $($f.FullName.Substring($root.Length+1))")
    }
}

# --- 2. Даты не по ISO (только строка "Обновлено:") ---
$skipDate = 'AI_NOTES_ARCHIVE|CHANGELOG|FACT_BASE|ROADMAP|AUDIT|CLOUD_DEPLOY'
foreach ($f in $mdFiles) {
    if ($f.Name -match $skipDate) { continue }
    $lines = Get-Content $f.FullName -Encoding UTF8 -ErrorAction SilentlyContinue
    for ($n = 0; $n -lt [Math]::Min(15, $lines.Count); $n++) {
        $ln = $lines[$n]
        if ($ln -match 'Обновлено:\s*(\d{4}-\d{2}-\d{2})') { break }
        if ($ln -match 'Обновлено:\s*(\d{2}\.\d{2}(\.\d{2,4})?)') {
            Add-Issue("ДАТА НЕ ISO (Обновлено): $($f.FullName.Substring($root.Length+1)): $($ln.Trim())")
        }
    }
}

# --- 3. Битые внутренние ссылки (](docs/xxx.md) или ](xxx.md)) ---
foreach ($f in $mdFiles) {
    $txt = Get-Content $f.FullName -Raw -Encoding UTF8 -ErrorAction SilentlyContinue
    $matches = [regex]::Matches($txt, '\]\(([^)#]+\.md)[^)]*\)')
    foreach ($m in $matches) {
        $link = $m.Groups[1].Value
        if ($link -match '^https?://') { continue }   # внешние URL не проверяем
        $clean = $link -replace '^/',''
        $dir = Split-Path -Parent $f.FullName
        try {
            $candidate = [System.IO.Path]::GetFullPath((Join-Path $dir $clean))
            if (-not (Test-Path $candidate)) {
                Add-Issue("БИТАЯ ССЫЛКА: $($f.FullName.Substring($root.Length+1)) -> $link")
            }
            if ($candidate -eq $f.FullName) {
                Add-Issue("САМОССЫЛКА: $($f.FullName.Substring($root.Length+1)) -> $link")
            }			
        } catch {
            Add-Issue("НЕВАЛИДНАЯ ССЫЛКА: $($f.FullName.Substring($root.Length+1)) -> $link")
        }
    }
}
# --- 3b. Якоря (file.md#anchor) ---
foreach ($f in $mdFiles) {
    $txt = Get-Content $f.FullName -Raw -Encoding UTF8 -ErrorAction SilentlyContinue
    $anchors = [regex]::Matches($txt, '\]\(([^)#]+\.md)#([^)]+)\)')
    foreach ($a in $anchors) {
        $target = $a.Groups[1].Value
        $anchor = $a.Groups[2].Value
        if ($target -match '^https?://') { continue }
        $dir = Split-Path -Parent $f.FullName
        try {
            $candidate = [System.IO.Path]::GetFullPath((Join-Path $dir $target))
            if (Test-Path $candidate) {
$targetTxt = Get-Content $candidate -Raw -Encoding UTF8 -ErrorAction SilentlyContinue
$norm = $anchor.ToLower() -replace '[^a-zа-яё0-9\s-]','' -replace '\s+','-' -replace '-+','-' -replace '^-|-$',''
# нормализуем ВСЕ заголовки файла и ищем совпадение
$headers = [regex]::Matches($targetTxt, '(?m)^#{1,6}\s+(.+)$') | ForEach-Object {
    $_.Groups[1].Value.ToLower() -replace '[^a-zа-яё0-9\s-]','' -replace '\s+','-' -replace '-+','-' -replace '^-|-$',''
}
if ($headers -notcontains $norm) {
                    Add-Warning("ЯКОРЬ НЕ НАЙДЕН: $($f.FullName.Substring($root.Length+1)) -> $($a.Value)")
                }
            }
        } catch { }
    }
}

# --- 4. Противоречия: пары взаимоисключающих утверждений в РАЗНЫХ файлах ---
# Реестр пар — во внешнем файле tools/claims.json (правится без изменения линтера).
$claimsFile = Join-Path $PSScriptRoot 'claims.json'
$contradictions = @()
if (Test-Path $claimsFile) {
    try {
        $claims = Get-Content $claimsFile -Raw -Encoding UTF8 | ConvertFrom-Json
        foreach ($p in $claims.pairs) { $contradictions += ,@([string]$p[0], [string]$p[1]) }
    } catch { Add-Warning "claims.json не прочитан: $($_.Exception.Message)" }
}
if ($contradictions.Count -eq 0) {
    $contradictions = @( @('память стабильна','память нестабильна') )
    Add-Warning "tools/claims.json пуст/нет — используется минимум по умолчанию"
}
foreach ($pair in $contradictions) {
    $a = $pair[0]; $b = $pair[1]
    $filesA = @(); $filesB = @()
    foreach ($f in $mdFiles) {
        $txt = Get-Content $f.FullName -Raw -Encoding UTF8 -ErrorAction SilentlyContinue
        $rel = $f.FullName.Substring($root.Length+1)
        if ($txt -match [regex]::Escape($a)) { $filesA += $rel }
        if ($txt -match [regex]::Escape($b)) { $filesB += $rel }
    }
    # противоречие = фраза A в одном файле, а B — в другом (не в одном и том же)
    foreach ($fa in $filesA) {
        foreach ($fb in $filesB) {
            if ($fa -ne $fb) {
                Add-Warning("ПРОТИВОРЕЧИЕ '$a' ($fa) ↔ '$b' ($fb)")
            }
        }
    }
}

# --- Вывод ---
$total = $mdFiles.Count
Write-Host "Проверено файлов: $total (без archive/backups)"
if ($warnings.Count -gt 0) {
    Write-Host "Предупреждений (не блокируют): $($warnings.Count)" -ForegroundColor Cyan
    $warnings | ForEach-Object { Write-Host "  - $_" -ForegroundColor Cyan }
}
if ($issues.Count -eq 0) {
    Write-Host "✅ Ошибок нет. Документация соответствует стандарту."
    exit 0
} else {
    Write-Host "⚠️ Ошибок: $($issues.Count)" -ForegroundColor Yellow
    $issues | ForEach-Object { Write-Host "  - $_" -ForegroundColor Yellow }
    exit 1
}
