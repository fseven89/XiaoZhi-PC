# tools/docs_check.ps1 — одна команда: lint_docs + check_docs (Docs-as-Code).
# Запуск: pwsh -NoProfile -ExecutionPolicy Bypass -File tools/docs_check.ps1
$root = Split-Path -Parent $PSScriptRoot
& pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'tools\lint_docs.ps1')
$lint = $LASTEXITCODE
& pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'tools\check_docs.ps1')
$check = $LASTEXITCODE
if ($lint -ne 0 -or $check -ne 0) { Write-Host "[docs] ❌ lint=$lint check=$check"; exit 1 }
Write-Host "[docs] ✅ lint + check OK"
exit 0