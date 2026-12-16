# netlify_set_env.ps1 — P3.27: залить на релей переменные для тревоги «дом жив».
# Значения берутся из .env и НЕ печатаются (маскируются в выводе).
#
# Что заливает: HEARTBEAT_TOKEN <- CLOUD_HEARTBEAT_SECRET, TG_BOT_TOKEN <- TELEGRAM_BOT_TOKEN,
#               TG_CHAT_ID <- TELEGRAM_ALLOWED_USER_ID, STALE_MIN=15, ALERT_EVERY_MIN=60
#
# Требует: netlify login (одноразово, откроет браузер) в папке netlify/.
param(
    [string]$NetlifyDir = "C:\XiaoZhi-PC\netlify",
    [string]$EnvFile    = "C:\XiaoZhi-PC\.env"
)

$ErrorActionPreference = "Stop"

function Read-EnvMap([string]$path) {
    $map = @{}
    foreach ($line in (Get-Content $path -Encoding utf8)) {
        if ($line -match '^\s*([A-Za-z0-9_]+)\s*=(.*)$') {
            $map[$matches[1]] = $matches[2].Trim()
        }
    }
    return $map
}

$envMap = Read-EnvMap $EnvFile
$pairs = [ordered]@{
    HEARTBEAT_TOKEN  = $envMap['CLOUD_HEARTBEAT_SECRET']
    TG_BOT_TOKEN     = $envMap['TELEGRAM_BOT_TOKEN']
    TG_CHAT_ID       = $envMap['TELEGRAM_ALLOWED_USER_ID']
    NTFY_TOPIC       = $envMap['PHONE_NTFY_TOPIC']   # релей публикует сюда файлы, принятые из Telegram
    STALE_MIN        = '15'
    ALERT_EVERY_MIN  = '60'
}

Push-Location $NetlifyDir
try {
    $status = (netlify status 2>&1 | Out-String)
    if ($status -match 'Not .*logged in') {
        Write-Host "[!] Нужен вход: выполни в папке netlify\ -> netlify login" -ForegroundColor Yellow
        exit 1
    }

    foreach ($key in $pairs.Keys) {
        $val = $pairs[$key]
        if ([string]::IsNullOrWhiteSpace($val)) {
            Write-Host ("[!] {0}: нет значения в .env — пропуск" -f $key) -ForegroundColor Yellow
            continue
        }
        $out = (netlify env:set $key $val --context production 2>&1 | Out-String)
        # маскируем значение, если CLI его отразил
        $shown = $out.Replace($val, '***')
        if ($shown -match 'Set environment variable') {
            Write-Host ("[ok] {0} = *** (длина {1})" -f $key, $val.Length) -ForegroundColor Green
        } else {
            Write-Host ("[?] {0}: " -f $key) -NoNewline; Write-Host ($shown.Trim())
        }
    }
    Write-Host "`nГотово. Проверка: netlify env:list --context production"
    Write-Host "После заливки — передеплой: netlify deploy --prod --dir ."
}
finally {
    Pop-Location
}
