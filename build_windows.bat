@echo off
echo ========================================
echo Voice Cloner - Build Windows Executable
echo Coqui TTS Official Version
echo ========================================
echo.

echo [1/4] Checking PyInstaller...
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo PyInstaller not found. Installing...
    pip install pyinstaller
)

echo.
echo [2/4] Cleaning old builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo.
echo [3/4] Building executable...
echo Note: Using --onedir for better compatibility with Torch + TTS
echo.

pyinstaller --noconsole ^
    --onedir ^
    --icon=assets\icon.ico ^
    --add-data "assets;assets" ^
    --add-data "configs;configs" ^
    --name "VoiceCloner" ^
    --hidden-import=torch ^
    --hidden-import=torchaudio ^
    --hidden-import=TTS ^
    --hidden-import=TTS.api ^
    --hidden-import=sounddevice ^
    --hidden-import=customtkinter ^
    --collect-all TTS ^
    --collect-all torch ^
    --collect-all torchaudio ^
    app.py

echo.
echo [4/4] Build complete!
echo Output: dist\VoiceCloner\
echo.
echo IMPORTANT:
echo - First run will download XTTS v2 model (~1.8GB)
echo - Model will be cached in %%LOCALAPPDATA%%\tts
echo - Distribute entire folder: dist\VoiceCloner\
echo.
echo ========================================
echo Run: dist\VoiceCloner\VoiceCloner.exe
echo ========================================
pause
