"""
语音识别问题快速修复
一键解决识别不准确问题
"""
import json
import os
import sys
import subprocess


def quick_fix():
    """快速修复配置"""
    print("=" * 70)
    print("  语音识别快速修复")
    print("=" * 70)
    
    config_file = "config.json"
    
    # 读取配置
    if not os.path.exists(config_file):
        print("\n[ERROR] 未找到配置文件")
        return
    
    with open(config_file, "r", encoding="utf-8") as f:
        config = json.load(f)
    
    # 备份
    backup = config_file + ".backup_" + str(int(__import__('time').time()))
    with open(backup, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4, ensure_ascii=False)
    print(f"\n[OK] 配置已备份: {backup}")
    
    # 修复1: 确保启用V2分析器
    config['audio']['use_v2_analyzer'] = True
    print("[OK] 启用V2音频分析器（高精度版）")
    
    # 修复2: 优化Whisper参数
    config['audio']['enable_whisper'] = True
    config['audio']['vad_threshold'] = 0.005  # 降低阈值
    config['audio']['buffer_seconds'] = 3  # 增加缓冲
    config['audio']['chunk_size'] = 512  # 更精细
    print("[OK] 优化音频参数（降低阈值、增加缓冲）")
    
    # 修复3: 降低检测阈值
    config['detection']['conflict_threshold'] = 40
    config['detection']['keyword_weight'] = 2.0
    print("[OK] 降低冲突检测阈值（更容易触发）")
    
    # 修复4: 设置日志级别为DEBUG以便排查
    config['logging']['level'] = 'DEBUG'
    print("[OK] 设置日志级别为DEBUG（方便排查问题）")
    
    # 保存
    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4, ensure_ascii=False)
    
    print("\n" + "=" * 70)
    print("  修复完成！")
    print("=" * 70)
    print("\n请按以下步骤操作:")
    print("1. 确保麦克风音量已调到最大")
    print("2. 在Windows声音设置中开启麦克风加强(+30dB)")
    print("3. 重新运行程序: python run_optimized.py")
    print("4. 对着麦克风大声、清晰地说出测试词语")
    print("5. 查看 logs/conflict_detection.log 中的DEBUG信息")
    print("\n测试词语建议:")
    print("  - '救命啊！'")
    print("  - '住手！'")
    print("  - '别打了！'")
    print("  - '啊！'")


def install_deps():
    """安装依赖"""
    print("\n" + "=" * 70)
    print("  安装依赖")
    print("=" * 70)
    
    deps = [
        "opencc-python-reimplemented",
    ]
    
    for dep in deps:
        print(f"\n安装 {dep}...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", dep, "-q"])
            print(f"[OK] {dep} 安装完成")
        except Exception as e:
            print(f"[WARN] {dep} 安装失败: {e}")


def show_tips():
    """显示使用技巧"""
    print("\n" + "=" * 70)
    print("  提高识别准确率的技巧")
    print("=" * 70)
    
    print("\n1. 麦克风设置:")
    print("   - Windows设置 -> 系统 -> 声音 -> 输入")
    print("   - 将输入音量调到 100%")
    print("   - 控制面板 -> 声音 -> 录制 -> 麦克风 -> 级别")
    print("   - 麦克风加强: +30dB")
    
    print("\n2. 说话方式:")
    print("   - 对着麦克风说话，距离5-10厘米")
    print("   - 说话要清晰、稍慢")
    print("   - 音量要足够大（比正常说话大声）")
    
    print("\n3. 环境要求:")
    print("   - 减少背景噪音")
    print("   - 避免回声")
    
    print("\n4. 程序设置:")
    print("   - 如果识别太慢，可以编辑config.json")
    print("   - 将 'whisper_model' 改为 'tiny'（更快但准确度稍低）")


def main():
    print("=" * 70)
    print("  语音识别问题修复工具")
    print("=" * 70)
    
    print("\n本工具将自动:")
    print("  1. 安装必要的依赖")
    print("  2. 优化配置文件")
    print("  3. 启用高精度识别模式")
    
    input("\n按回车键开始修复...")
    
    # 安装依赖
    install_deps()
    
    # 应用修复
    quick_fix()
    
    # 显示技巧
    show_tips()
    
    print("\n" + "=" * 70)
    print("  修复完成，请重新运行程序测试！")
    print("=" * 70)


if __name__ == "__main__":
    main()
