# Vibe Sound Production - PowerShell Launcher
# More reliable than .bat for UTF-8

$Host.UI.RawUI.WindowTitle = "Vibe Sound Production"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  Vibe Sound Production" -ForegroundColor Magenta
Write-Host "  AI Assistant for Sound Engineers" -ForegroundColor Gray
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

Set-Location "C:\Users\ARKESTR\my-projects\vibe-sound-pro"

# Check Python
$pythonCmd = $null
$pythonCommands = @("python", "py", "python3")

foreach ($cmd in $pythonCommands) {
    try {
        $version = & $cmd --version 2>$null
        if ($version) {
            $pythonCmd = $cmd
            Write-Host "[OK] Found: $version" -ForegroundColor Green
            break
        }
    } catch {}
}

if (-not $pythonCmd) {
    Write-Host "[ERROR] Python not found! Install Python 3.8+" -ForegroundColor Red
    Write-Host "Download: https://python.org" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

# Check dependencies
Write-Host "[INFO] Checking dependencies..." -ForegroundColor Cyan
try {
    & $pythonCmd -c "import yaml" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[INFO] Installing dependencies..." -ForegroundColor Yellow
        & $pythonCmd -m pip install -r requirements.txt
    }
} catch {}

# Launch GUI
Write-Host ""
Write-Host "[LAUNCH] Starting GUI..." -ForegroundColor Green
Write-Host ""

& $pythonCmd gui.py

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "[ERROR] Launch failed!" -ForegroundColor Red
    Read-Host "Press Enter to exit"
}
