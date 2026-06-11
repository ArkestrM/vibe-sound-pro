# Install Vibe Sound FL Studio Script
# Копирует Python-скрипт в папку FL Studio для запуска изнутри

$FLSettingsPath = "$env:USERPROFILE\Documents\Image-Line\FL Studio\Settings"
$StartupPath = "$FLSettingsPath\Startup"
$ScriptSource = "$PSScriptRoot\vibe_sound_fl.py"

Write-Host "== Vibe Sound — установка в FL Studio ==" -ForegroundColor Cyan

# Проверяем FL Studio
if (-not (Test-Path $FLSettingsPath)) {
    Write-Host "FL Studio не найден по пути:" -ForegroundColor Red
    Write-Host $FLSettingsPath
    Write-Host ""
    Write-Host "Убедитесь, что FL Studio установлен и вы запускали его хотя бы раз." -ForegroundColor Yellow
    exit 1
}

# Создаем папку Startup
if (-not (Test-Path $StartupPath)) {
    New-Item -ItemType Directory -Path $StartupPath -Force | Out-Null
    Write-Host "Создана папка: $StartupPath" -ForegroundColor Green
}

# Копируем скрипт
$TargetPath = "$StartupPath\vibe_sound_fl.py"
Copy-Item -Path $ScriptSource -Destination $TargetPath -Force
Write-Host "Скрипт установлен: $TargetPath" -ForegroundColor Green

Write-Host ""
Write-Host "=== Установка завершена ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "Как запускать:" -ForegroundColor White
Write-Host "  1. Перезапустите FL Studio (если был открыт)" -ForegroundColor Gray
Write-Host "  2. В FL Studio: Tools -> Scripts -> Vibe Sound" -ForegroundColor Gray
Write-Host "  3. Введите промпт и нажмите 'Сгенерировать и применить'" -ForegroundColor Gray
Write-Host ""
Write-Host "Что произойдет:" -ForegroundColor White
Write-Host "  - AI проанализирует ваш запрос" -ForegroundColor Gray
Write-Host "  - Выберет цепочку плагинов" -ForegroundColor Gray
Write-Host "  - Автоматически загрузит их в микшер FL Studio" -ForegroundColor Gray
