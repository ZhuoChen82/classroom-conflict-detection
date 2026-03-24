# 教室冲突检测系统 (Classroom Conflict Detection System)

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.5+-green.svg)](https://opencv.org/)

基于音视频多模态分析的实时冲突检测系统，适用于教室、会议室等场景的安全监控。

## ✨ 功能特性

- 🎤 **音频分析**：语音识别 + 音量检测 + 关键词检测
- 📹 **视频分析**：运动检测 + 人体检测 + 行为分析  
- 🧠 **智能融合**：多模态特征融合 + 时序建模
- ⚡ **实时预警**：自动截图 + JSON日志 + 可视化界面
- 🔧 **灵活配置**：JSON配置文件 + 多级灵敏度调节

## 🖼️ 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                      数据采集层                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ AudioCapture │  │ VideoCapture │  │  TimestampSync   │  │
│  └──────┬───────┘  └──────┬───────┘  └──────────────────┘  │
│         │                  │                                │
│         └────────┬─────────┘                                │
│                  ▼                                          │
│         ┌──────────────────┐                                │
│         │  AudioAnalyzer   │  ← Whisper语音识别            │
│         │  VideoAnalyzer   │  ← OpenCV运动检测             │
│         └────────┬─────────┘                                │
│                  ▼                                          │
│         ┌──────────────────┐                                │
│         │ FusionAnalyzer   │  ← 多模态融合决策              │
│         └────────┬─────────┘                                │
│                  ▼                                          │
│         ┌──────────────────┐                                │
│         │  AlertManager    │  ← 预警输出                    │
│         └──────────────────┘                                │
└─────────────────────────────────────────────────────────────┘
```

## 🚀 快速开始

### 环境要求

- Python 3.8+
- Windows/Linux/macOS
- 麦克风（必需）
- 摄像头（可选）

### 安装步骤

```bash
# 1. 克隆仓库
git clone https://github.com/yourusername/conflict-detection.git
cd conflict-detection

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行程序
python run_optimized.py
```

### Windows一键启动

```bash
# 双击运行
一键启动.bat
```

## 🎮 使用方法

### 基本操作

| 按键 | 功能 |
|------|------|
| `Q` | 退出程序 |
| `S` | 手动截图 |
| `R` | 重置统计 |

### 触发预警

**方式1：语音触发**
- 说出关键词："救命"、"住手"、"别打了"、"啊" 等

**方式2：音量触发**
- 大声喊叫或发出较大声响

**方式3：运动触发**
- 在摄像头前做出剧烈动作

## ⚙️ 配置说明

编辑 `config.json`：

```json
{
    "audio": {
        "enable_whisper": true,       // 启用语音识别
        "vad_threshold": 0.005,       // 音量阈值
        "buffer_seconds": 3           // 音频缓冲时间
    },
    "detection": {
        "conflict_threshold": 40,     // 冲突触发阈值
        "alert_cooldown_seconds": 3   // 预警冷却时间
    },
    "output": {
        "save_alerts": true,          // 保存预警截图
        "alert_dir": "alerts"         // 保存目录
    }
}
```

## 📊 性能指标

| 指标 | 数值 |
|------|------|
| 实时FPS | 25-30 |
| 音频延迟 | < 1秒 |
| 检测准确率 | > 85% |
| CPU占用 | 10-15% |
| 内存占用 | ~500MB |

## 🛠️ 技术栈

- **Python 3.8+** - 核心语言
- **OpenCV** - 视频处理和计算机视觉
- **Whisper** - 语音识别 (OpenAI)
- **PyAudio** - 音频采集
- **NumPy** - 数值计算
- **OpenCC** - 繁简转换

## 📁 项目结构

```
conflict-detection/
├── conflict_detection/        # 核心程序包
│   ├── analyzer.py           # 音频/视频分析器
│   ├── analyzer_v2.py        # V2优化版分析器
│   ├── capture.py            # 音视频采集
│   ├── config.py             # 配置管理
│   ├── logger.py             # 日志系统
│   ├── main.py               # 主程序入口
│   └── output.py             # 输出和UI
├── run_optimized.py          # 启动脚本
├── config.json               # 配置文件
├── requirements.txt          # 依赖列表
├── 一键启动.bat              # Windows启动脚本
├── install_dependencies.bat  # 依赖安装脚本
└── README.md                 # 项目说明
```

## 🔧 高级配置

### 切换Whisper模型

编辑 `config.json`：

```json
{
    "audio": {
        "whisper_model": "small"   // tiny/base/small/medium
    }
}
```

| 模型 | 大小 | 速度 | 准确度 |
|------|------|------|--------|
| tiny | 39MB | 最快 | 一般 |
| base | 74MB | 快 | 良好 |
| small | 244MB | 中等 | 很好 |
| medium | 769MB | 慢 | 优秀 |

### 离线部署

```bash
# 1. 下载离线包
python download_packages.py

# 2. 复制到内网电脑
# 复制 deployment_package/ 目录

# 3. 离线安装
install_offline.bat
```

## 📝 日志和输出

### 输出文件

- `alerts/alert_*.jpg` - 预警截图
- `alerts/alert_*.json` - 预警数据
- `logs/conflict_detection.log` - 运行日志
- `screenshot_*.jpg` - 手动截图

### 日志查看

```bash
# 实时查看
tail -f logs/conflict_detection.log
```

## 🐛 故障排除

### 问题1：无法打开摄像头

**解决**：
- 检查摄像头是否被其他程序占用
- 修改 `config.json` 中的视频源：`"source": 0` 改为 `"source": 1`

### 问题2：语音识别不准确

**解决**：
```bash
# 运行修复工具
python fix_speech_recognition.py
```

### 问题3：程序启动失败

**解决**：
```bash
# 检查依赖
pip install -r requirements.txt

# 检查Python版本
python --version  # 需要 3.8+
```

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 📄 许可证

本项目采用 [MIT](LICENSE) 许可证

## 🙏 致谢

- [OpenAI Whisper](https://github.com/openai/whisper) - 语音识别
- [OpenCV](https://opencv.org/) - 计算机视觉
- [OpenCC](https://github.com/BYVoid/OpenCC) - 中文繁简转换

## 📞 联系方式

如有问题或建议，欢迎提交 [Issue](https://github.com/yourusername/conflict-detection/issues)

---

**注意**：本项目仅供学习和研究使用，请勿用于非法用途。
