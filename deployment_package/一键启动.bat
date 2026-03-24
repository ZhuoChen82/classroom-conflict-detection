@echo off
chcp 65001 >nul
title 教室冲突检测系统
echo.
echo  ╔═══════════════════════════════════════════════════════════╗
echo  ║                                                           ║
echo  ║          教室冲突检测系统 - 一键启动                      ║
echo  ║                                                           ║
echo  ╚═══════════════════════════════════════════════════════════╝
echo.

:: 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo  [错误] 未找到Python
    echo.
    echo  请先安装Python 3.8或更高版本
    echo  下载地址: https://www.python.org/downloads/
    echo.
    echo  安装时请勾选 "Add Python to PATH"
    echo.
    start https://www.python.org/downloads/
    pause
    exit /b 1
)

echo  [OK] Python版本:
python --version
echo.

:: 检查关键依赖
echo  检查依赖...
python -c "import numpy" >nul 2>&1
if errorlevel 1 (
    echo  [错误] 依赖未安装
    echo.
    echo  请选择安装方式：
    echo    1. 在线安装（需要网络）- 运行 install_dependencies.bat
    echo    2. 离线安装 - 运行 install_offline.bat
    echo.
    pause
    exit /b 1
)

echo  [OK] 依赖检查通过
echo.

:: 创建必要目录
if not exist "alerts" mkdir alerts
if not exist "logs" mkdir logs

:: 启动程序
echo  ╔═══════════════════════════════════════════════════════════╗
echo  ║  正在启动冲突检测系统...                                    ║
echo  ║                                                           ║
echo  ║  操作说明：                                               ║
echo  ║    Q - 退出程序                                          ║
echo  ║    S - 手动截图                                          ║
echo  ║    R - 重置统计                                          ║
echo  ║                                                           ║
echo  ║  提示：对着麦克风/摄像头说话或做动作来测试预警功能      ║
echo  ╚═══════════════════════════════════════════════════════════╝
echo.

python run_optimized.py

echo.
echo  程序已退出
pause
