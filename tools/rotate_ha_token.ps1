# rotate_ha_token.ps1 — замена долгоживущего токена Home Assistant.
# Нужен после утечки/компрометации HA_TOKEN. Значения не печатаются, ввод скрытый.
#
# Что делает:
#   1) спрашивает новый токен скрытым вводом (создать: HA → Профиль → Безопасность → Долгоживущие токены);
#   2) проверяет его живым вызовом GET <HA_URL>/api/ ;
#   3) обновляет HA_TOKEN в .env (с бэкапом);
#   4) напоминает перезапустить контур и удалить старый токен.
param(
    [string]$EnvFile = "C:\XiaoZhi-PC\.env"
)

$ErrorActionPreference = "Stop"

function Get-EnvVal([string]$file, [string]$key) {
    $m = Select-String -Path $file -Pattern ("^" + [regex]::Escape($key) + "=(.+)$")
    if ($m) { return $m.Matches[0].Groups[1].Value.Trim() }
    return ""
}

$haUrl = Get-EnvVal $EnvFile 'HA_URL'
if (-not $haUrl) { $haUrl = "http://127.0.0.1:8123" }

Write-Host "=== РОТАЦИЯ ТОКЕНА HOME ASSISTANT ==="
Write-Host "Создай новый токен: $haUrl → Профиль → Безопасность → Долгоживущие токены → Создать"
$sec = Read-Host "Вставь НОВЫЙ токен (ввод скрыт)" -AsSecureString
$plain = [System.Net.NetworkCredential]::new("", $sec).Password
if (-not $plain -or $plain.Length -lt 40) {
    Write-Host "[!] Похоже, это не токен HA. Отмена." -ForegroundColor Red
    exit 1
}

Write-Host "[1/3] Проверка токена живым вызовом..."
try {
    $r = Invoke-RestMethod -Uri "$haUrl/api/" -Headers @{ Authorization = "Bearer $plain" } -TimeoutSec 15
    if ($r.message -ne "API running.") { throw "неожиданный ответ: $($r.message)" }
    Write-Host "      ok: $($r.message)" -ForegroundColor Green
} catch {
    Write-Host "[!] Токен не принят: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

Write-Host "[2/3] Обновление .env (бэкап)..."
$ts = Get-Date -Format "yyyyMMdd-HHmmss"
Copy-Item $EnvFile ("C:\XiaoZhi-PC\backups\.env.$ts.bak") -Force
$raw = [IO.File]::ReadAllText($EnvFile)
$old = Get-EnvVal $EnvFile 'HA_TOKEN'
$raw = $raw -replace '(?m)^HA_TOKEN=.*$', ("HA_TOKEN=" + $plain)
[IO.File]::WriteAllText($EnvFile, $raw, (New-Object Text.UTF8Encoding($false)))
Write-Host ("      HA_TOKEN: было " + $old.Length + " симв., стало " + $plain.Length + " симв.")

Write-Host "[3/3] Готово. Дальше:"
Write-Host "      .\sync_johnny.ps1        # контур подхватит новый токен (от админа)"
Write-Host "      удалить старый токен в HA → Профиль → Безопасность → Долгоживущие токены"
