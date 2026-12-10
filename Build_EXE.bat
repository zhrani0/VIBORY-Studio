@echo off
setlocal
cd /d "%~dp0"
title NOVA Studio - Build EXE

if not exist ".venv\Scripts\python.exe" (
  echo Run Run.bat once first, then run this file.
  pause
  exit /b 1
)
if not exist "ffmpeg\bin\ffmpeg.exe" (
  echo Run Run.bat once first so FFmpeg gets downloaded.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" -m pip install pyinstaller
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --collect-data cv2 --collect-all faster_whisper --collect-all ctranslate2 --collect-all onnxruntime --collect-all tokenizers --exclude-module yt_dlp --name NovaStudio --icon icon.ico app.py
if errorlevel 1 goto :fail

xcopy "luts" "dist\NovaStudio\luts\" /E /I /Y >nul
xcopy "ffmpeg" "dist\NovaStudio\ffmpeg\" /E /I /Y >nul
copy /Y "logo.png" "dist\NovaStudio\logo.png" >nul
xcopy "fonts" "dist\NovaStudio\fonts\" /E /I /Y >nul

echo.
echo Done! Your program is in:  dist\NovaStudio\NovaStudio.exe
echo You can copy the whole dist\NovaStudio folder anywhere.
explorer "dist\NovaStudio"
pause
exit /b

:fail
echo Build failed.
pause
exit /b 1
