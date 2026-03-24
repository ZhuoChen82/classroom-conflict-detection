"""
麦克风测试脚本
检测麦克风是否正常工作，并显示实时音量
"""
import numpy as np
import pyaudio
import sys
import time

# 音频参数
CHUNK = 1024
FORMAT = pyaudio.paFloat32
CHANNELS = 1
RATE = 16000

def test_microphone():
    """测试麦克风"""
    print("=" * 60)
    print("  麦克风测试工具")
    print("=" * 60)
    print("\n正在初始化音频...")
    
    try:
        p = pyaudio.PyAudio()
        
        # 列出可用设备
        print("\n可用音频输入设备:")
        input_devices = []
        for i in range(p.get_device_count()):
            info = p.get_device_info_by_index(i)
            if info['maxInputChannels'] > 0:
                input_devices.append((i, info['name']))
                print(f"  [{i}] {info['name']}")
        
        if not input_devices:
            print("✗ 未找到输入设备！请检查麦克风连接")
            return
        
        # 使用默认设备或让用户选择
        device_index = None
        if len(input_devices) == 1:
            device_index = input_devices[0][0]
            print(f"\n使用唯一可用设备: [{device_index}] {input_devices[0][1]}")
        else:
            print("\n请从上面列表中选择设备编号（直接回车使用默认）:")
            try:
                choice = input("> ").strip()
                if choice:
                    device_index = int(choice)
            except:
                device_index = None
        
        # 打开音频流
        stream = p.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=RATE,
            input=True,
            input_device_index=device_index,
            frames_per_buffer=CHUNK
        )
        
        print("\n✓ 音频流已打开")
        print("\n" + "=" * 60)
        print("  开始测试 - 对着麦克风说话/喊叫")
        print("=" * 60)
        print("\n音量显示（按 Ctrl+C 停止）:\n")
        
        # 音量历史用于平滑显示
        volume_history = []
        
        while True:
            # 读取音频数据
            data = stream.read(CHUNK, exception_on_overflow=False)
            audio_data = np.frombuffer(data, dtype=np.float32)
            
            # 计算音量（RMS）
            volume = np.sqrt(np.mean(audio_data**2))
            volume_history.append(volume)
            
            # 保持最近20个样本
            if len(volume_history) > 20:
                volume_history.pop(0)
            
            # 平滑音量
            smooth_volume = np.mean(volume_history)
            
            # 显示音量条
            bar_length = int(smooth_volume * 500)  # 放大以便观察
            bar_length = min(bar_length, 50)  # 最大50个字符
            bar = "█" * bar_length + "░" * (50 - bar_length)
            
            # 根据音量显示不同颜色（通过符号）
            if smooth_volume > 0.1:
                status = "🔴 高"
            elif smooth_volume > 0.05:
                status = "🟡 中"
            elif smooth_volume > 0.02:
                status = "🟢 低"
            else:
                status = "⚪ 无"
            
            # 清除行并打印
            print(f"\r[{bar}] {smooth_volume:.4f} {status}", end="", flush=True)
            
            # 如果音量足够高，给出反馈
            if smooth_volume > 0.15:
                print(f"\n💥 检测到高音量！({smooth_volume:.4f})")
            
            time.sleep(0.05)  # 20fps更新
            
    except KeyboardInterrupt:
        print("\n\n✓ 测试已停止")
    except Exception as e:
        print(f"\n✗ 错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            stream.stop_stream()
            stream.close()
        except:
            pass
        try:
            p.terminate()
        except:
            pass
        
        print("\n" + "=" * 60)
        print("  测试结果解读")
        print("=" * 60)
        print("音量值参考：")
        print("  0.000-0.005: 静音/环境噪音")
        print("  0.005-0.020: 轻声说话")
        print("  0.020-0.050: 正常说话 (vad_threshold默认0.02)")
        print("  0.050-0.100: 大声说话")
        print("  0.100-0.200: 喊叫/拍手")
        print("  0.200+     : 非常大的声音")
        print("\n建议：")
        print("  - 正常说话应达到 0.02 以上")
        print("  - 如果低于 0.01，请调高麦克风音量或加强")
        print("  - 如果一直为 0，请检查麦克风是否被占用")
        print("=" * 60)


def quick_test():
    """快速测试 - 只显示是否有声音"""
    print("快速测试麦克风...")
    
    try:
        p = pyaudio.PyAudio()
        stream = p.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=RATE,
            input=True,
            frames_per_buffer=CHUNK
        )
        
        # 采集1秒数据
        frames = []
        for _ in range(0, int(RATE / CHUNK)):
            data = stream.read(CHUNK, exception_on_overflow=False)
            frames.append(np.frombuffer(data, dtype=np.float32))
        
        audio_data = np.concatenate(frames)
        volume = np.sqrt(np.mean(audio_data**2))
        max_volume = np.max(np.abs(audio_data))
        
        stream.stop_stream()
        stream.close()
        p.terminate()
        
        print(f"\n测试结果:")
        print(f"  平均音量: {volume:.4f}")
        print(f"  最大音量: {max_volume:.4f}")
        
        if volume > 0.02:
            print("  ✓ 麦克风工作正常（检测到足够音量）")
        elif volume > 0.005:
            print("  ⚠ 麦克风有反应但音量较低（建议调高麦克风音量）")
        else:
            print("  ✗ 麦克风几乎没有反应（请检查麦克风设置）")
            
    except Exception as e:
        print(f"✗ 测试失败: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="麦克风测试工具")
    parser.add_argument("--quick", "-q", action="store_true", help="快速测试模式")
    args = parser.parse_args()
    
    if args.quick:
        quick_test()
    else:
        test_microphone()
