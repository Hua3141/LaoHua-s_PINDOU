@echo off
chcp 65001 >nul
REM ==========================================
REM  模板生成器 - Windows EXE 打包脚本
REM  必须在 envForDNN conda 环境中打包
REM  输出位置: E:\Out\模板生成器\
REM ==========================================

set PYTHON=D:\SOFTWARE\Anaconda\envs\temp0814\python.exe
set OUT_DIR=E:\Out
set APP_NAME=模板生成器

echo [1/3] 清理旧构建...
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
rmdir /s /q "%OUT_DIR%\%APP_NAME%" 2>nul

echo [2/3] 执行 PyInstaller 打包...
"%PYTHON%" -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --windowed ^
    --onedir ^
    --contents-directory "." ^
    --distpath "%OUT_DIR%" ^
    --workpath "%TEMP%\PINDOU_build" ^
    --name "%APP_NAME%" ^
    --icon "win.ico" ^
    --add-data "Colour;Colour" ^
    --exclude-module matplotlib ^
    --exclude-module scipy ^
    --exclude-module pandas ^
    --exclude-module PyQt5 ^
    --exclude-module PyQt6 ^
    --exclude-module PySide2 ^
    --exclude-module PySide6 ^
    --exclude-module pytest ^
    main.py
if errorlevel 1 (
    echo 打包失败！
    pause
    exit /b 1
)

echo [3/3] 准备运行时目录与资源...
if not exist "%OUT_DIR%\%APP_NAME%\Data_Waiting" mkdir "%OUT_DIR%\%APP_NAME%\Data_Waiting"
if not exist "%OUT_DIR%\%APP_NAME%\Result" mkdir "%OUT_DIR%\%APP_NAME%\Result"
copy /y "win.ico" "%OUT_DIR%\%APP_NAME%\" >nul

echo.
echo ==========================================
echo  打包完成！
echo  输出目录: %OUT_DIR%\%APP_NAME%\
echo  可执行文件: %OUT_DIR%\%APP_NAME%\%APP_NAME%.exe
echo ==========================================
pause
