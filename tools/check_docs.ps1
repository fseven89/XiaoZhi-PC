# tools/check_docs.ps1
# Проверяет: тулы, johnny-tuned, WHEA, RMA, кодировку. exit 0 = ок, 1 = есть расхождения.
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$issues = @()

# 1) Тулов ПК — замер
$tools = (Select-String -Path (Join-Path $root 'pc_agent.py') -Pattern '@mcp\.tool\(\)').Count
$bad = Select-String -Path (Join-Path $root 'docs\*.md'), (Join-Path $root 'README.md') -Pattern '4[0-9] (тул|MCP|инструмент)' -ErrorAction SilentlyContinue | Where-Object { $_.Line -notmatch "$tools" -and $_.Filename -notmatch 'CHANGELOG|AUDIT|ROADMAP' }
if ($bad) { $issues += "Тулов: замер $tools, но в docs: $($bad.Count) строк с другим числом" }

# 2) johnny-local — только история
$jl = Select-String -Path (Join-Path $root 'docs\*.md'), (Join-Path $root 'README.md') -Pattern 'johnny-local' -ErrorAction SilentlyContinue | Where-Object { $_.Filename -notmatch 'ARCHIVE|FACT_BASE|AUDIT|ROADMAP|AI_NOTES|FACTS_GENERATED' }
if ($jl) { $issues += "johnny-local в живых файлах: $($jl.Count) (должно быть только в истории)" }

# 3) WHEA 47 за 48ч — есть?
$whea = (Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-WHEA-Logger'; Id=47; StartTime=(Get-Date).AddHours(-48)} -EA SilentlyContinue).Count
if ($whea -gt 0) { Write-Host "[WARN] WHEA 47 за 48ч: $whea — проверить README (Kingston)" -ForegroundColor Yellow }

# 4) RMA v2 — чистый?
$rma = Join-Path $root 'docs\RMA_EVIDENCE_2026-12-12_v2.md'
if (Test-Path $rma) {
    $b = [IO.File]::ReadAllBytes($rma)
    if ($b -contains 0) { $issues += "RMA v2: NUL-байты" }
}

if ($issues.Count -eq 0) { Write-Host "✅ Факты в docs соответствуют замерам."; exit 0 }
else { Write-Host "⚠️ Расхождения:"; $issues | ForEach-Object { Write-Host "  - $_" }; exit 1 }