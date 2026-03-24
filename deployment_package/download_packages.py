"""
离线包下载工具
用于在有网络的电脑下载所有依赖，以便离线安装

使用方法:
    python download_packages.py
    
下载完成后，将 packages/ 目录复制到内网电脑
"""
import subprocess
import sys
import os

def download_packages():
    """下载所有依赖包"""
    print("=" * 60)
    print("  离线包下载工具")
    print("=" * 60)
    print("\n将下载以下依赖包到 packages/ 目录：")
    print("  - numpy")
    print("  - opencv-python")
    print("  - pyaudio")
    print("  - openai-whisper")
    print("  - opencc-python-reimplemented")
    print("  - psutil")
    print("")
    
    # 创建packages目录
    if not os.path.exists("packages"):
        os.makedirs("packages")
        print("[OK] 创建 packages/ 目录")
    
    # 下载依赖
    print("\n开始下载...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "download",
            "-r", "requirements.txt",
            "-d", "packages",
            "--only-binary=:all:",  # 只下载二进制包
            "--platform", "win_amd64",  # Windows 64位
            "--python-version", f"{sys.version_info.major}.{sys.version_info.minor}",
        ])
        print("\n[OK] 所有依赖包下载完成！")
        print(f"保存位置: {os.path.abspath('packages')}")
        
    except Exception as e:
        print(f"\n[ERROR] 下载失败: {e}")
        print("尝试不使用平台限制下载...")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "download",
                "-r", "requirements.txt",
                "-d", "packages",
            ])
            print("\n[OK] 下载完成！")
        except Exception as e2:
            print(f"\n[ERROR] 下载失败: {e2}")
            return False
    
    # 列出下载的文件
    print("\n下载的文件列表:")
    files = os.listdir("packages")
    for f in sorted(files):
        size = os.path.getsize(os.path.join("packages", f)) / (1024*1024)
        print(f"  - {f} ({size:.1f} MB)")
    
    total_size = sum(os.path.getsize(os.path.join("packages", f)) for f in files) / (1024*1024)
    print(f"\n总大小: {total_size:.1f} MB")
    
    print("\n" + "=" * 60)
    print("  使用说明")
    print("=" * 60)
    print("1. 将 packages/ 目录复制到内网电脑")
    print("2. 在内网电脑运行:")
    print("     pip install --no-index --find-links=packages -r requirements.txt")
    print("")
    print("或者直接运行:")
    print("     install_offline.bat")
    
    return True


def create_offline_install_script():
    """创建离线安装脚本"""
    script_content = '''@echo off
chcp 65001 >nul
title 离线安装依赖
echo ==========================================
echo   离线安装依赖
echo ==========================================
echo.

if not exist "packages" (
    echo [错误] 未找到 packages/ 目录
    echo 请先在有网络的电脑上运行 download_packages.py
    pause
    exit /b 1
)

echo [OK] 找到 packages/ 目录
echo 开始安装...
echo.

pip install --no-index --find-links=packages -r requirements.txt

if errorlevel 1 (
    echo [错误] 安装失败
    pause
    exit /b 1
)

echo.
echo [OK] 依赖安装完成！
pause
'''
    
    with open("install_offline.bat", "w", encoding="utf-8") as f:
        f.write(script_content)
    
    print("\n[OK] 已创建离线安装脚本: install_offline.bat")


if __name__ == "__main__":
    if download_packages():
        create_offline_install_script()
