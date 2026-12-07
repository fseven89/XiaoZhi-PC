# update_project_diary.ps1 — P0.11: автосводка дневника проекта из git log
# Запуск: .\tools\update_project_diary.ps1
# Результат: workspace/project_diary.md обновлён записями за последние 7 дней

$ErrorActionPreference = "Stop"
$BASE_DIR = "C:\XiaoZhi-PC"
$DIARY_PATH = Join-Path $BASE_DIR "workspace\project_diary.md"
$LOG_FILE = Join-Path $BASE_DIR "logs\update_project_diary.log"

function Write-Log {
    param([string]$Message, [string]$Level = "INFO")
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $entry = "[$ts] [$Level] $Message"
    Write-Host $entry
    Add-Content -Path $LOG_FILE -Value $entry -Encoding UTF8
}

Write-Log "=== Обновление дневника проекта ==="

# Получаем git log за последние 7 дней
$gitLog = git -C $BASE_DIR log --since='7 days ago' --pretty=format:'%ad | %s' --date=short 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Log "git log недоступен: $gitLog" "ERROR"
    exit 1
}

$commits = $gitLog -split "`n" | Where-Object { $_.Trim() }
Write-Log "Коммитов за 7 дней: $($commits.Count)"

# Формируем записи дневника
$diaryLines = @()
$diaryLines += "# Дневник проекта XiaoZhi-PC"
$diaryLines += ""
$diaryLines += "**Обновлено:** $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
$diaryLines += "**Период:** последние 7 дней"
$diaryLines += ""
$diaryLines += "## Хронология изменений"
$diaryLines += ""

foreach ($commit in $commits) {
    if ($commit -match '^(\d{4}-\d{2}-\d{2}) \| (.+)$') {
        $date = $matches[1]
        $message = $matches[2]
        $diaryLines += "- **$date** — $message"
    }
}

$diaryLines += ""
$diaryLines += "## Статистика"
$diaryLines += ""
$diaryLines += "- Всего коммитов за 7 дней: $($commits.Count)"
$diaryLines += "- Фиксов: $(($commits | Select-String 'fix').Count)"
$diaryLines += "- Фич: $(($commits | Select-String 'feat').Count)"
$diaryLines += "- Документация: $(($commits | Select-String 'docs').Count)"

# Пишем дневник
$diaryLines | Set-Content -Path $DIARY_PATH -Encoding UTF8
Write-Log "Дневник обновлён: $DIARY_PATH"
Write-Log "=== Готово ==="
exit 0