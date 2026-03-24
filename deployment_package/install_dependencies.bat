@echo off
chcp 65001 >nul
title 安装依赖
echo ==========================================
echo   安装程序依赖
echo ==========================================
echo.

:: 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python
    echo 请先安装Python 3.8或更高版本
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [OK] Python版本:
python --version
echo.

:: 升级pip
echo [1/5] 升级pip...
python -m pip install --upgrade pip

:: 安装numpy
echo [2/5] 安装 numpy...
pip install numpy -i https://pypi.tuna.tsinghua.edu.cn/simple

:: 安装opencv
echo [3/5] 安装 opencv-python...
pip install opencv-python -i https://pypi.tuna.tsinghua.edu.cn/simple

:: 安装pyaudio (可能需要特殊处理)
echo [4/5] 安装 pyaudio...
pip install pyaudio -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
    echo [警告] PyAudio安装失败
    echo 尝试从本地whl文件安装...
    
    :: 查找whl文件
    for %%f in (PyAudio-*.whl) do (
        echo 找到: %%f
        pip install "%%f"
        goto :pyaudio_done
    )
    
    echo [错误] PyAudio安装失败
    echo 请手动下载对应版本的whl文件:
    echo https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
    echo 然后运行: pip install PyAudio-xxx.whl
    pause
)
:pyaudio_done

:: 安装whisper
echo [5/5] 安装 openai-whisper...
pip install openai-whisper -i https://pypi.tuna.tsinghua.edu.cn/simple

echo.
echo ==========================================
echo 依赖安装完成！
echo ==========================================
echo 现在可以运行 start.bat 启动程序
echo.
pause
