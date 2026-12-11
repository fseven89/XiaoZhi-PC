# add_doc_status.ps1 — массово добавить блок "> Статус: ..." в канон-документацию
# Регламент: .md — UTF-8 без BOM; перед правкой — бэкап; перечитать и подтвердить.
# Запуск: powershell -NoProfile -ExecutionPolicy Bypass -File tools\add_doc_status.ps1

$ErrorActionPreference = 'Stop'
$root = 'C:\XiaoZhi-PC'
$ts = Get-Date -Format 'yyyyMMdd_HHmmss'
$bakDir = Join-Path $root ("backups\doc_status_$ts")
New-Item -ItemType Directory -Path $bakDir -Force | Out-Null

# Карта: относительный путь -> статус
$map = [ordered]@{
    'docs\README.md'                 = '✅ канон'
    'docs\DEV_RULES.md'              = '✅ канон'
    'docs\ARCHITECTURE.md'           = '✅ канон'
    'docs\HARDWARE_PASSPORT.md'      = '✅ канон'
    'docs\CLOUD_DEPLOY.md'           = '✅ канон'
    'docs\ROADMAP.md'                = '✅ канон'
    'docs\CHANGELOG.md'              = '✅ канон'
    'docs\KNOWLEDGE_BASE.md'         = '🟡 живой (канон сути)'
    'docs\PROJECT_FILES_GUIDE.md'    = '🟡 живой'
    'docs\INSTRUCTION_FOR_DUMMIES.md'= '🟡 живой'
    'docs\AI_NOTES.md'               = '🟡 живой'
    'docs\FACT_BASE_2026-12-04.md'   = '🟡 живой'
    'docs\AUDIT_2026-12-04.md'       = '🟡 живой'
    'docs\OTA_SAFETY_NOTES.md'       = '🟡 требует правки'
    'docs\VOICE_TEST_SCENARIO.md'    = '🟡 живой'
    'tools\cleanup_plan.md'          = '🟡 служебный'
    'workspace\MASTER_CONTEXT.md'    = '🟡 служебный'
    'workspace\notes.md'             = '🟡 служебный'
    'workspace\project_diary.md'     = '🟡 служебный'
}

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$added = 0
$skipped = 0
$failed = 0

foreach ($rel in $map.Keys) {
    $path = Join-Path $root $rel
    if (-not (Test-Path $path)) {
        Write-Host "ПРОПУСК (нет файла): $rel"
        $failed++
        continue
    }
    $lines = [System.IO.File]::ReadAllLines($path, [System.Text.Encoding]::UTF8)
    # уже есть статус?
    $head = ($lines | Select-Object -First 15) -join "`n"
    if ($head -match 'Статус:') {
        Write-Host "УЖЕ ЕСТЬ: $rel"
        $skipped++
        continue
    }
    # найти первый заголовок "# "
    $idx = -1
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match '^#\s') { $idx = $i; break }
    }
    if ($idx -lt 0) {
        Write-Host "ПРОПУСК (нет заголовка #): $rel"
        $failed++
        continue
    }
    # бэкап
    $bakName = ($rel -replace '[\\/]', '__')
    Copy-Item $path (Join-Path $bakDir $bakName) -Force

    # сборка нового массива
    $statusLine = "> Статус: $($map[$rel]) · Обновлено: 2026-12-10"
    $new = New-Object System.Collections.Generic.List[string]
    for ($i = 0; $i -le $idx; $i++) { $new.Add($lines[$i]) }
    $new.Add('')
    $new.Add($statusLine)
    for ($i = $idx + 1; $i -lt $lines.Count; $i++) { $new.Add($lines[$i]) }

    [System.IO.File]::WriteAllLines($path, $new, $utf8NoBom)
    Write-Host "ДОБАВЛЕН: $rel -> $($map[$rel])"
    $added++
}

Write-Host ""
Write-Host "=== ИТОГ: добавлено $added, уже было $skipped, пропущено/ошибка $failed ==="
Write-Host "Бэкапы: $bakDir"
