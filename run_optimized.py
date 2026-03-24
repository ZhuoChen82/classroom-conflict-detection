"""
教室冲突检测系统 - 优化版启动脚本

使用方法:
    python run_optimized.py

配置文件:
    config.json (自动创建)

日志文件:
    logs/conflict_detection.log
"""
import sys
import os

# 确保可以导入模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from conflict_detection.main import main
    
    if __name__ == '__main__':
        sys.exit(main())
        
except ImportError as e:
    print(f"导入错误: {e}")
    print("\n请确保已安装依赖:")
    print("  pip install opencv-python numpy pyaudio")
    print("\n可选依赖（用于语音识别）:")
    print("  pip install openai-whisper")
    sys.exit(1)
except Exception as e:
    print(f"启动失败: {e}")
    sys.exit(1)
