# rotate_telegram_token.ps1 — P1.8: ротация токена Telegram-бота без утечек в чат/логи.
#
# Что делает:
#   1) спрашивает НОВЫЙ токен скрытым вводом (не печатается и не пишется в историю);
#   2) делает бэкапы .env;
#   3) обновляет в .env: TELEGRAM_BOT_TOKEN и TELEGRAM_NOTIFY_URL (релей Netlify + новый токен);
#   4) проверяет новый токен через релей (getMe) — печатает только ok/имя бота;
#   5) возвращает .env на место при провале проверки.
#
# Запуск (после того как в BotFather сделал /revoke и получил новый токен):
#   .\tools\rotate_telegram_token.ps1
#   .\tools\rotate_telegram_token.ps1 -Relay https://<другой-релей>.netlify.app

param(
    [string]$Relay = "https://johnny-tg-relay.netlify.app",
    [switch]$SkipRestart
)

$ErrorActionPreference = "Stop"
$BASE = "C:\XiaoZhi-PC"
$ENV_PATH = Join-Path $BASE ".env"

function Backup-Env {
    $ts = Get-Date -Format "yyyyMMdd-HHmmss"
    $dst = Join-Path $BASE ("backups\.env." + $ts + ".bak")
    Copy-Item $ENV_PATH $dst -Force
    return $dst
}

Write-Host "=== РОТАЦИЯ ТОКЕНА TELEGRAM-БОТА (P1.8) ==="
Write-Host "Сначала: BotFather -> /revoke (или /token) -> получи новый токен."
$sec = Read-Host "Вставь НОВЫЙ токен (ввод скрыт)" -AsSecureString
$plain = [System.Net.NetworkCredential]::new("", $sec).Password
if (-not $plain -or $plain.Length -lt 20 -or $plain -notmatch '^[0-9]{6,}:[A-Za-z0-9_\-]{20,}$') {
    Write-Host "[!] Похоже, это не токен бота (ожидается <digits>:<base64url>). Отмена." -ForegroundColor Red
    exit 1
}

Write-Host "[1/4] Бэкап .env..."
$bak = Backup-Env
Write-Host "      $bak"

Write-Host "[2/4] Проверка нового токена через релей..."
$api = $Relay.TrimEnd("/")
try {
    $r = Invoke-RestMethod -Uri "$api/bot$plain/getMe" -TimeoutSec 25
    if (-not $r.ok) { throw "ok=false" }
    Write-Host ("      ok = " + $r.ok + " | бот: " + $r.result.username) -ForegroundColor Green
} catch {
    Write-Host "[!] Новый токен не работает через релей: $_" -ForegroundColor Red
    Write-Host "    .env не изменён."
    exit 1
}
$plain = $null

Write-Host "[3/4] Обновление .env..."
$raw = [IO.File]::ReadAllText($ENV_PATH)
$oldTok = ([regex]::Match($raw, '(?m)^TELEGRAM_BOT_TOKEN=(.+)$')).Groups[1].Value.Trim()
$newTok = ([System.Net.NetworkCredential]::new("", $sec)).Password

$raw = $raw -replace '(?m)^TELEGRAM_BOT_TOKEN=.*$', "TELEGRAM_BOT_TOKEN=$newTok"
$notify = "$api/bot$newTok/sendMessage"
if ($raw -match '(?m)^TELEGRAM_NOTIFY_URL=') {
    $raw = $raw -replace '(?m)^TELEGRAM_NOTIFY_URL=.*$', "TELEGRAM_NOTIFY_URL=$notify"
} else {
    $raw = $raw.TrimEnd("`r`n") + "`r`nTELEGRAM_NOTIFY_URL=$notify`r`n"
}
[IO.File]::WriteAllText($ENV_PATH, $raw, (New-Object Text.UTF8Encoding($false)))
Write-Host ("      TELEGRAM_BOT_TOKEN: было " + $oldTok.Length + " симв., стало " + $newTok.Length + " симв.")
Write-Host ("      TELEGRAM_NOTIFY_URL -> " + $api + "/bot<новый>/sendMessage")

Write-Host "[4/4] Готово. Дальше (от администратора):"
if (-not $SkipRestart) {
    Write-Host "      .\sync_johnny.ps1                      # контур подхватит новый токен"
    Write-Host "      .\tools\netlify_set_env.ps1            # ВАЖНО: релей держит СВОЮ копию токена (иначе тревоги упадут в 401)"
    Write-Host "      cd netlify; netlify deploy --prod       # передеплой после заливки переменных"
}
Write-Host "      docker compose up -d --force-recreate homeassistant   # HA подхватит TELEGRAM_NOTIFY_URL"
Write-Host ""
Write-Host "Проверка после рестарта: отправь себе уведомление и посмотри logs\inbox_listener.log / логи HA."
