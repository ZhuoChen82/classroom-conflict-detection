"""
配置文件管理
支持热更新
"""
import json
import os
from pathlib import Path

DEFAULT_CONFIG = {
    # 音频设置
    'audio': {
        'sample_rate': 16000,
        'chunk_size': 1024,
        'channels': 1,
        'vad_threshold': 0.005,
        'buffer_seconds': 2,
        'enable_whisper': True,  # 默认关闭以提高实时性
        'whisper_model': 'base',
    },
    
    # 视频设置
    'video': {
        'width': 640,
        'height': 480,
        'fps': 30,
        'buffer_frames': 30,
        'analysis_interval': 5,  # 每N帧分析一次
    },
    
    # 检测参数
    'detection': {
        'conflict_threshold': 60,
        'alert_cooldown_seconds': 5,
        'time_window_seconds': 3,  # 分析时间窗口
        'motion_threshold': 15,
        'volume_threshold': 20,
        'keyword_weight': 1.5,
        'motion_weight': 1.0,
        'temporal_window': 5,  # 时序分析窗口大小
    },
    
    # 日志设置
    'logging': {
        'level': 'INFO',
        'file': 'logs/conflict_detection.log',
        'max_bytes': 10*1024*1024,  # 10MB
        'backup_count': 5,
    },
    
    # 性能监控
    'metrics': {
        'enabled': True,
        'report_interval': 10,  # 每10秒报告一次
    },
    
    # 输出设置
    'output': {
        'save_alerts': True,
        'alert_dir': 'alerts',
        'display': True,
    }
}

# 冲突关键词库（分级）
CONFLICT_KEYWORDS = {
    'high': ['打', '杀', '死', '救命', '住手', '放开', '别动'],  # 高风险词
    'medium': ['骂', '吵', '滚', '妈的', '混蛋', '傻逼'],  # 中风险词
    'low': ['啊', '哇', '呀', '喂'],  # 情绪词
}

class Config:
    """配置管理器"""
    def __init__(self, config_file='config.json'):
        self.config_file = config_file
        self.config = self._load_config()
    
    def _load_config(self):
        """加载配置，如果不存在则创建默认配置"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                # 合并用户配置和默认配置
                return self._merge_config(DEFAULT_CONFIG, user_config)
            except Exception as e:
                print(f"[Config] 加载配置失败: {e}, 使用默认配置")
        
        # 创建默认配置文件
        self._save_default_config()
        return DEFAULT_CONFIG.copy()
    
    def _merge_config(self, default, user):
        """递归合并配置"""
        result = default.copy()
        for key, value in user.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_config(result[key], value)
            else:
                result[key] = value
        return result
    
    def _save_default_config(self):
        """保存默认配置"""
        try:
            os.makedirs(os.path.dirname(self.config_file) or '.', exist_ok=True)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(DEFAULT_CONFIG, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"[Config] 保存默认配置失败: {e}")
    
    def get(self, key_path, default=None):
        """
        获取配置值，支持点号路径
        例如: config.get('audio.sample_rate')
        """
        keys = key_path.split('.')
        value = self.config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value
    
    def set(self, key_path, value):
        """设置配置值"""
        keys = key_path.split('.')
        config = self.config
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        config[keys[-1]] = value
    
    def reload(self):
        """重新加载配置"""
        self.config = self._load_config()
    
    def save(self):
        """保存当前配置"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"[Config] 保存配置失败: {e}")

# 全局配置实例
config = Config()
