# lint_docs.ps1 — автопроверка документации XiaoZhi-PC по DOC_STANDARD.md
# Проверяет: битые внутренние ссылки, даты не по ISO, отсутствие блока Статус, противоречия между файлами.
# Запуск: powershell -NoProfile -ExecutionPolicy Bypass -File tools\lint_docs.ps1
# Выход: код 0 = ок, 1 = есть нарушения.

$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$issues = New-Object System.Collections.Generic.List[string]
$warnings = New-Object System.Collections.Generic.List[string]
# Сканируем ТОЛЬКО собственную документацию: корень + docs/. Исключаем venv, xiaozhi-esp32 (клон), .git, archive, backups, node_modules.
$exclude = '\\venv\\|\\xiaozhi-esp32\\|\\.git\\|\\archive\\|\\backups\\|\\node_modules\\|\\.ollama\\|\\.pytest_cache\\'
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

# --- 2. Даты не по ISO (только в блоке метаданных, первые 8 строк) ---
foreach ($f in $mdFiles) {
    $lines = Get-Content $f.FullName -Encoding UTF8 -ErrorAction SilentlyContinue
    $max = [Math]::Min(8, $lines.Count)
    for ($n = 0; $n -lt $max; $n++) {
        $ln = $lines[$n]
        # ISO-дата уже есть — ок; иначе ловим ДД.ММ или ДД.ММ.ГГГГ в метаданных
        if ($ln -match '\b\d{4}-\d{2}-\d{2}\b') { break }
        if ($ln -match '\b\d{2}\.\d{2}(\.\d{2,4})?\b') {
            Add-Issue("ДАТА НЕ ISO (метаданные, строка $($n+1)): $($f.FullName.Substring($root.Length+1)): $($ln.Trim().Substring(0,[Math]::Min(60,$ln.Trim().Length)))")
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
        $clean = $link -replace '\.\./','' -replace '^/',''
        $dir = Split-Path -Parent $f.FullName
        try {
            $candidate = [System.IO.Path]::GetFullPath((Join-Path $dir $clean))
            if (-not (Test-Path $candidate)) {
                Add-Issue("БИТАЯ ССЫЛКА: $($f.FullName.Substring($root.Length+1)) -> $link")
            }
        } catch {
            Add-Issue("НЕВАЛИДНАЯ ССЫЛКА: $($f.FullName.Substring($root.Length+1)) -> $link")
        }
    }
}

# --- 4. Противоречия: пары взаимоисключающих утверждений в РАЗНЫХ файлах ---
$contradictions = @(
    @('память стабильна','память нестабильна'),
    @('память стабильна','память виновата'),
    @('память ни при чём','память виновата'),
    @('память ни при чём','память нестабильна')
)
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
