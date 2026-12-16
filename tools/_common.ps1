# _common.ps1 — общие хелперы инструментов tools/*.ps1 (P2.20).
# Подключение из скрипта: . "$PSScriptRoot\_common.ps1"
# Правьте здесь, а не копируйте в каждый скрипт: дубли ловит tools/gen_project_map.ps1.

function Rel([string]$path, [string]$root) {
    if (-not $root) { $root = Split-Path -Parent $PSScriptRoot }
    if ($path.StartsWith($root)) { return $path.Substring($root.Length + 1) }
    return $path
}

function Step($text) { Write-Host ("[ * ] " + $text) -ForegroundColor Cyan }
function Ok($text) { Write-Host ("[ OK ] " + $text) -ForegroundColor Green }
function Warn($text) { Write-Host ("[WARN] " + $text) -ForegroundColor Yellow }
