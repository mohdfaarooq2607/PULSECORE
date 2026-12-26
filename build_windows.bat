@echo off
setlocal
cd /d "%~dp0"
echo ========================================
echo PULSECORE Cross-Platform - Windows EXE
echo ========================================
py -3.11 --version >nul 2>&1
if errorlevel 1 (
  echo Python 3.11 was not found. Install Python 3.11 64-bit first.
  pause
  exit /b 1
)
if not exist "models\model_bundle.json" (
  echo Model bundle missing. Training it now...
  py -3.11 -m venv .venv
  call .venv\Scripts\activate
  python -m pip install --upgrade pip
  pip install -r requirements-training.txt
  python train_model.py
  if errorlevel 1 (echo Model training failed.& pause & exit /b 1)
) else (
  py -3.11 -m venv .venv
  call .venv\Scripts\activate
)
pip install kivy==2.3.1 pyinstaller
pyinstaller --noconfirm --clean --windowed --name PULSECORE --icon "assets\heartwise.ico" --add-data "models;models" --add-data "supabase_config.json;." --add-data "assets;assets" main.py
if errorlevel 1 (echo Build failed. See errors above.& pause & exit /b 1)
echo.
echo SUCCESS: dist\PULSECORE\PULSECORE.exe
pause
