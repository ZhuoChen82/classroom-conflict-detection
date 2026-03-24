"""
一键设置最灵敏配置
用于测试预警功能
"""
import json
import os
import sys

# 最灵敏的配置
SENSITIVE_CONFIG = {
    "audio": {
        "sample_rate": 16000,
        "chunk_size": 512,
        "channels": 1,
        "vad_threshold": 0.005,
        "buffer_seconds": 1,
        "enable_whisper": False,
        "whisper_model": "base"
    },
    "video": {
        "width": 640,
        "height": 480,
        "fps": 30,
        "buffer_frames": 30,
        "analysis_interval": 5
    },
    "detection": {
        "conflict_threshold": 30,
        "alert_cooldown_seconds": 3,
        "time_window_seconds": 2,
        "motion_threshold": 10,
        "volume_threshold": 10,
        "keyword_weight": 1.5,
        "motion_weight": 1.0,
        "temporal_window": 3
    },
    "logging": {
        "level": "INFO",
        "file": "logs/conflict_detection.log",
        "max_bytes": 10485760,
        "backup_count": 5
    },
    "metrics": {
        "enabled": True,
        "report_interval": 10
    },
    "output": {
        "save_alerts": True,
        "alert_dir": "alerts",
        "display": True
    }
}


def apply_sensitive_config():
    config_file = "config.json"
    
    print("=" * 60)
    print("  设置最灵敏配置")
    print("=" * 60)
    
    # 备份原配置
    if os.path.exists(config_file):
        backup = config_file + ".backup"
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                original = f.read()
            with open(backup, "w", encoding="utf-8") as f:
                f.write(original)
            print("[OK] 原配置已备份到: {}".format(backup))
        except Exception as e:
            print("[WARN] 备份失败: {}".format(e))
    
    # 写入灵敏配置
    try:
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(SENSITIVE_CONFIG, f, indent=4, ensure_ascii=False)
        print("[OK] 灵敏配置已写入: {}".format(config_file))
    except Exception as e:
        print("[ERROR] 写入失败: {}".format(e))
        return False
    
    print("\n" + "=" * 60)
    print("  关键更改对比")
    print("=" * 60)
    print("{:<25} {:<15} {:<15}".format("参数", "原值", "新值"))
    print("-" * 60)
    print("{:<25} {:<15} {:<15} <-- 更敏感".format("VAD阈值", "0.02", "0.005"))
    print("{:<25} {:<15} {:<15} <-- 更容易触发".format("冲突阈值", "60", "30"))
    print("{:<25} {:<15} {:<15} <-- 更低音量触发".format("音量阈值", "20", "10"))
    print("{:<25} {:<15} {:<15} <-- 更低延迟".format("音频缓冲", "2秒", "1秒"))
    print("{:<25} {:<15} {:<15} <-- 更快重复预警".format("预警冷却", "5秒", "3秒"))
    print("{:<25} {:<15} {:<15} <-- 更精细".format("音频块大小", "1024", "512"))
    print("=" * 60)
    
    print("\nWindows麦克风设置建议：")
    print("  1. 右键任务栏扬声器 -> 打开声音设置")
    print("  2. 输入 -> 设备属性 -> 音量调到100%")
    print("  3. 控制面板 -> 声音 -> 录制 -> 麦克风")
    print("  4. 级别 -> 麦克风加强: +30dB")
    print("  5. 增强 -> 取消勾选'噪音抑制'")
    
    print("\n测试方法：")
    print("  - 运行: python run_optimized.py")
    print("  - 对着麦克风大声喊叫或拍手")
    print("  - 观察UI上的音量条是否变长")
    print("  - 分数超过30会触发预警")
    
    print("\n注意：灵敏模式可能产生更多误报，测试后建议恢复备份配置")
    
    return True


def restore_backup():
    """恢复备份配置"""
    backup = "config.json.backup"
    config_file = "config.json"
    
    if not os.path.exists(backup):
        print("[ERROR] 未找到备份文件")
        return False
    
    try:
        with open(backup, "r", encoding="utf-8") as f:
            original = f.read()
        with open(config_file, "w", encoding="utf-8") as f:
            f.write(original)
        print("[OK] 配置已恢复到原始状态")
        return True
    except Exception as e:
        print("[ERROR] 恢复失败: {}".format(e))
        return False


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="设置冲突检测灵敏度")
    parser.add_argument("--restore", "-r", action="store_true", help="恢复备份配置")
    args = parser.parse_args()
    
    if args.restore:
        restore_backup()
    else:
        apply_sensitive_config()
