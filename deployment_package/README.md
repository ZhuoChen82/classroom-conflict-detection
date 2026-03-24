# 教室冲突检测系统 - 离线部署包

## 📦 包含内容

本部署包包含运行教室冲突检测系统所需的全部文件。

## 🚀 快速开始

### 1. 环境要求
- Windows 7/10/11 操作系统
- Python 3.8 或更高版本
- 麦克风（用于音频检测）
- 摄像头（用于视频检测，可选）

### 2. 安装步骤

**如果电脑有网络：**
```
双击运行: install_dependencies.bat
```

**如果电脑无网络（离线安装）：**
1. 在有网络的电脑上运行 `python download_packages.py`
2. 将生成的 `packages/` 目录复制到本文件夹
3. 双击运行 `install_offline.bat`

### 3. 启动程序

```
双击运行: 一键启动.bat
```

或者命令行启动：
```bash
python run_optimized.py
```

## 📋 文件说明

| 文件 | 说明 |
|------|------|
| `一键启动.bat` | 推荐使用的一键启动脚本 |
| `start.bat` | 标准启动脚本 |
| `install_dependencies.bat` | 在线安装依赖 |
| `install_offline.bat` | 离线安装依赖 |
| `download_packages.py` | 下载离线安装包（需网络） |
| `run_optimized.py` | 主程序入口 |
| `config.json` | 配置文件 |
| `requirements.txt` | Python依赖列表 |
| `fix_speech_recognition.py` | 语音识别修复工具 |
| `部署说明.md` | 详细部署文档 |
| `conflict_detection/` | 核心程序目录 |

## ⚙️ 配置

编辑 `config.json` 可以修改程序配置：

```json
{
    "audio": {
        "enable_whisper": true,    // 启用语音识别
        "vad_threshold": 0.005     // 音量阈值（越小越敏感）
    },
    "detection": {
        "conflict_threshold": 40    // 冲突阈值（越小越容易触发）
    }
}
```

## 🎮 使用方法

1. **启动程序**后，会打开摄像头画面
2. **对着麦克风说话**，程序会识别语音内容
3. **做出剧烈动作**，程序会检测运动
4. **触发预警**：当风险分数超过阈值时，会弹出预警并保存截图

**操作按键：**
- `Q` - 退出
- `S` - 截图
- `R` - 重置统计

## 📝 输出文件

程序运行后会生成：
- `alerts/` - 预警截图和JSON数据
- `logs/` - 运行日志
- `screenshot_*.jpg` - 手动截图

## 🔧 常见问题

**Q: 提示"未找到Python"**
A: 请安装Python 3.8+，下载地址：https://www.python.org/downloads/

**Q: 依赖安装失败**
A: PyAudio可能需要手动安装，从 https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio 下载对应版本的whl文件

**Q: 摄像头无法打开**
A: 检查摄像头是否被其他程序占用，或修改config.json中的source值

**Q: 语音识别不准确**
A: 运行 `python fix_speech_recognition.py` 自动修复，或调高麦克风音量

## 📞 技术支持

如有问题，请查看：
- 详细部署文档：`部署说明.md`
- 运行日志：`logs/conflict_detection.log`

## 📄 版本信息

- 版本：v2.0
- 日期：2026-03-24
- Python要求：3.8+
