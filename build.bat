@echo off
REM 一键打包成单文件 exe (~10-15MB)
REM 需要先 uv sync --group dev 安装 pyinstaller

setlocal
cd /d "%~dp0"

uv run pyinstaller ^
    --noconfirm ^
    --onefile ^
    --windowed ^
    --name "ClaudeSounds" ^
    --add-data "assets/default_sounds;assets/default_sounds" ^
    --add-data "assets/scripts;assets/scripts" ^
    launcher.py

echo.
echo 完成! 产物位于 dist\ClaudeSounds.exe
endlocal
