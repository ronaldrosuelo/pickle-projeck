@echo off
REM Build script for Pickle Flow
REM This script rebuilds the executable with your latest code

echo Building Pickle Flow executable...
.\.venv\Scripts\pyinstaller.exe PickleFlow.spec --distpath dist --workpath build

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ✓ Build successful!
    echo.
    echo Executable created at: dist\PickleFlow.exe
    echo.
    echo Next steps:
    echo 1. To create the installer, you need to install InnoSetup from:
    echo    https://jrsoftware.org/isdl.php
    echo.
    echo 2. After installing InnoSetup, run: iscc installer.iss
    echo.
) else (
    echo.
    echo ✗ Build failed!
    echo.
)

pause
