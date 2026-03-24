"""
教室冲突检测系统 - 优化版

功能：
- 音视频多模态实时分析
- 智能融合决策
- 可视化监控界面
"""

__version__ = '2.0.0'
__author__ = 'AI Assistant'

from .config import config, CONFLICT_KEYWORDS
from .logger import logger, metrics, setup_logger
from .capture import AudioCapture, VideoCapture, DataSynchronizer
from .analyzer import AudioAnalyzer, VideoAnalyzer, FusionAnalyzer, FusionResult
from .analyzer_v2 import AudioAnalyzerV2
from .output import AlertManager, UIRenderer

__all__ = [
    'config',
    'CONFLICT_KEYWORDS',
    'logger',
    'metrics',
    'setup_logger',
    'AudioCapture',
    'VideoCapture',
    'DataSynchronizer',
    'AudioAnalyzer',
    'VideoAnalyzer',
    'FusionAnalyzer',
    'FusionResult',
    'AlertManager',
    'UIRenderer',
]
