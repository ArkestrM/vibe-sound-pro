Write-Host "== Vibe Sound Production Environment Doctor ==" -ForegroundColor Cyan
Write-Host "(Adapted from windows-qa-engineer skill)" -ForegroundColor Gray

# Python
python -c "import platform; print('Platform:', platform.platform()); print('Python:', platform.python_version())"

# Core deps
$deps = @("pywinauto", "yaml", "requests", "rich", "click", "pydantic", "PIL")
foreach ($dep in $deps) {
    try {
        python -c "import $dep; print('$dep import OK')" 2>$null
        Write-Host "  [OK] $dep" -ForegroundColor Green
    } catch {
        Write-Host "  [MISSING] $dep" -ForegroundColor Red
    }
}

# Vibe Sound modules
$modules = @("vibe_sound.automation.windows_automation", "vibe_sound.automation.fl_studio_automation", "vibe_sound.automation.qa_helpers", "vibe_sound.fl_controller.fl_studio_api")
foreach ($mod in $modules) {
    try {
        python -c "import $mod; print('$mod OK')" 2>$null
        Write-Host "  [OK] $mod" -ForegroundColor Green
    } catch {
        Write-Host "  [FAIL] $mod" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "If all modules are [OK] -- environment is ready for UI Automation." -ForegroundColor Green
Write-Host "If [MISSING] -- run: pip install -r requirements.txt" -ForegroundColor Yellow
