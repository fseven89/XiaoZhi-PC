# build_johnny_fw.ps1 — сборка прошивки XiaoZhi-PC (P0.4)
# Использование: .\build_johnny_fw.ps1 [-Clean] [-SkipDocker]
# Результат: xiaozhi-esp32\build\xiaozhi.bin + лог в logs\build_johnny_fw.log

param(
    [switch]$Clean,
    [switch]$SkipDocker
)

$ErrorActionPreference = "Stop"
$BASE_DIR = "C:\XiaoZhi-PC"
$LOG_FILE = Join-Path $BASE_DIR "logs\build_johnny_fw.log"
$BIN_PATH = Join-Path $BASE_DIR "xiaozhi-esp32\build\xiaozhi.bin"

function Write-Log {
    param([string]$Message, [string]$Level = "INFO")
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $entry = "[$ts] [$Level] $Message"
    Write-Host $entry
    Add-Content -Path $LOG_FILE -Value $entry -Encoding UTF8
}

Write-Log "=== Сборка прошивки XiaoZhi-PC запущена ==="

# Проверка: docker запущен?
if (-not $SkipDocker) {
    Write-Log "Проверка Docker..."
    try {
        $dockerInfo = docker info 2>&1
        if ($LASTEXITCODE -ne 0) {
            Write-Log "Docker не отвечает. Запустите Docker Desktop." "ERROR"
            exit 1
        }
        Write-Log "Docker: OK"
    } catch {
        Write-Log "Docker недоступен: $_" "ERROR"
        exit 1
    }
}

# Проверка: sdkconfig.docker существует?
$sdkconfigPath = Join-Path $BASE_DIR "xiaozhi-esp32\sdkconfig.docker"
if (-not (Test-Path $sdkconfigPath)) {
    Write-Log "sdkconfig.docker не найден: $sdkconfigPath" "ERROR"
    exit 1
}
Write-Log "sdkconfig.docker: найден"

# Очистка (если -Clean)
if ($Clean) {
    Write-Log "Очистка build/..."
    $buildDir = Join-Path $BASE_DIR "xiaozhi-esp32\build"
    if (Test-Path $buildDir) {
        Remove-Item -Path $buildDir -Recurse -Force
        Write-Log "build/ очищен"
    }
}

# Сборка через docker compose
Write-Log "Запуск сборки через docker compose (профиль firmware)..."
$composeCmd = @"
docker compose --profile firmware run --rm xiaozhi-idf-builder idf.py -D SDKCONFIG=/project/sdkconfig.docker build
"@

try {
    $buildOutput = Invoke-Expression $composeCmd 2>&1
    $buildOutput | ForEach-Object { Write-Log $_ }
    
    if ($LASTEXITCODE -ne 0) {
        Write-Log "Сборка завершилась с ошибкой (код $LASTEXITCODE)" "ERROR"
        exit 1
    }
    Write-Log "Сборка: OK"
} catch {
    Write-Log "Исключение при сборке: $_" "ERROR"
    exit 1
}

# Проверка результата
if (-not (Test-Path $BIN_PATH)) {
    Write-Log "xiaozhi.bin не найден после сборки: $BIN_PATH" "ERROR"
    exit 1
}

$binInfo = Get-Item $BIN_PATH
$sizeMB = [math]::Round($binInfo.Length / 1MB, 2)
Write-Log "Результат: xiaozhi.bin ($sizeMB МБ, $($binInfo.LastWriteTime))"

# SHA-256 для проверки целостности
$sha256 = (Get-FileHash $BIN_PATH -Algorithm SHA256).Hash
Write-Log "SHA-256: $sha256"

Write-Log "=== Сборка завершена успешно ==="
exit 0