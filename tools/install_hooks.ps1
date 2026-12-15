# tools/install_hooks.ps1 — подключает версионированные git-хуки (tools/githooks) через core.hooksPath.
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    git config core.hooksPath tools/githooks
    $p = git config core.hooksPath
    Write-Host "[hooks] core.hooksPath = $p"
    $hook = Join-Path $root 'tools\githooks\pre-commit'
    if (Test-Path $hook) { Write-Host "[hooks] pre-commit на месте: $hook" } else { Write-Host "[hooks] ОШИБКА: нет $hook"; exit 1 }
} finally { Pop-Location }