@echo off
chcp 65001 >nul
title 教室冲突检测系统
echo ==========================================
echo   教室冲突检测系统 - 启动脚本
echo ==========================================
echo.

:: 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请先安装Python 3.8+
    pause
    exit /b 1
)

echo [OK] Python已安装
python --version
echo.

:: 检查依赖
echo 检查依赖...
python -c "import numpy, cv2, pyaudio" >nul 2>&1
if errorlevel 1 (
    echo [警告] 部分依赖未安装
    echo 请运行: install_dependencies.bat
    pause
    exit /b 1
)

echo [OK] 依赖检查通过
echo.

:: 启动程序
echo 启动冲突检测系统...
echo 按 Q 退出程序
echo.
python run_optimized.py

pause
