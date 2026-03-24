"""
日志系统
支持结构化日志和分级输出
"""
import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from datetime import datetime

from .config import config

class ColoredFormatter(logging.Formatter):
    """带颜色的日志格式化器"""
    
    # ANSI颜色码
    COLORS = {
        'DEBUG': '\033[36m',      # 青色
        'INFO': '\033[32m',       # 绿色
        'WARNING': '\033[33m',    # 黄色
        'ERROR': '\033[31m',      # 红色
        'CRITICAL': '\033[35m',   # 紫色
        'RESET': '\033[0m'        # 重置
    }
    
    def __init__(self, fmt=None, datefmt=None, use_color=True):
        super().__init__(fmt, datefmt)
        self.use_color = use_color and sys.platform != 'win32'
    
    def format(self, record):
        if self.use_color:
            levelname = record.levelname
            if levelname in self.COLORS:
                record.levelname = f"{self.COLORS[levelname]}{levelname}{self.COLORS['RESET']}"
        return super().format(record)


def setup_logger(name='conflict_detection'):
    """
    设置日志系统
    
    Returns:
        logging.Logger: 配置好的日志器
    """
    # 获取配置
    log_level = config.get('logging.level', 'INFO')
    log_file = config.get('logging.file', 'logs/conflict_detection.log')
    max_bytes = config.get('logging.max_bytes', 10*1024*1024)
    backup_count = config.get('logging.backup_count', 5)
    
    # 创建日志器
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # 清除已有处理器
    logger.handlers.clear()
    
    # 创建格式器
    fmt = '[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s'
    datefmt = '%Y-%m-%d %H:%M:%S'
    
    # 控制台处理器（带颜色）
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)
    console_formatter = ColoredFormatter(fmt, datefmt, use_color=True)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # 文件处理器
    if log_file:
        try:
            os.makedirs(os.path.dirname(log_file) or '.', exist_ok=True)
            file_handler = RotatingFileHandler(
                log_file, maxBytes=max_bytes, backupCount=backup_count,
                encoding='utf-8'
            )
            file_handler.setLevel(logging.DEBUG)
            file_formatter = logging.Formatter(fmt, datefmt)
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)
        except Exception as e:
            logger.error(f"无法创建文件日志处理器: {e}")
    
    return logger


# 全局日志器
logger = setup_logger()


class MetricsCollector:
    """
    性能指标收集器
    
    收集FPS、延迟、CPU/内存使用等指标
    """
    
    def __init__(self):
        self.enabled = config.get('metrics.enabled', True)
        self.report_interval = config.get('metrics.report_interval', 10)
        
        self.frame_count = 0
        self.last_report_time = datetime.now()
        self.fps_history = []
        
        # 延迟统计
        self.latency_stats = {
            'audio': [],
            'video': [],
            'fusion': []
        }
        
        # 检测统计
        self.detection_stats = {
            'total_frames': 0,
            'conflict_detected': 0,
            'alerts_sent': 0
        }
        
        self._try_import_psutil()
    
    def _try_import_psutil(self):
        """尝试导入psutil用于系统监控"""
        self.psutil_available = False
        try:
            import psutil
            self.psutil = psutil
            self.psutil_available = True
        except ImportError:
            logger.warning("psutil未安装，无法监控系统资源使用")
    
    def record_frame(self):
        """记录一帧处理"""
        if not self.enabled:
            return
        
        self.frame_count += 1
        self.detection_stats['total_frames'] += 1
        
        now = datetime.now()
        elapsed = (now - self.last_report_time).total_seconds()
        
        if elapsed >= self.report_interval:
            fps = self.frame_count / elapsed
            self.fps_history.append(fps)
            
            # 限制历史记录大小
            if len(self.fps_history) > 60:
                self.fps_history = self.fps_history[-60:]
            
            # 报告性能指标
            self._report_metrics(fps)
            
            # 重置计数器
            self.frame_count = 0
            self.last_report_time = now
    
    def _report_metrics(self, current_fps):
        """报告性能指标"""
        avg_fps = sum(self.fps_history) / len(self.fps_history) if self.fps_history else 0
        
        msg = f"[性能] FPS: {current_fps:.1f} (平均: {avg_fps:.1f})"
        
        # 系统资源
        if self.psutil_available:
            cpu = self.psutil.cpu_percent()
            memory = self.psutil.virtual_memory()
            msg += f" | CPU: {cpu:.1f}% | 内存: {memory.percent:.1f}%"
        
        # 检测统计
        stats = self.detection_stats
        conflict_rate = (stats['conflict_detected'] / max(stats['total_frames'], 1)) * 100
        msg += f" | 冲突帧率: {conflict_rate:.2f}% | 预警次数: {stats['alerts_sent']}"
        
        logger.info(msg)
    
    def record_latency(self, module, latency_ms):
        """记录模块延迟"""
        if not self.enabled or module not in self.latency_stats:
            return
        
        self.latency_stats[module].append(latency_ms)
        
        # 限制历史记录大小
        if len(self.latency_stats[module]) > 100:
            self.latency_stats[module] = self.latency_stats[module][-100:]
    
    def record_detection(self, is_conflict, alert_sent=False):
        """记录检测结果"""
        if not self.enabled:
            return
        
        if is_conflict:
            self.detection_stats['conflict_detected'] += 1
        if alert_sent:
            self.detection_stats['alerts_sent'] += 1
    
    def get_summary(self):
        """获取性能摘要"""
        summary = {
            'avg_fps': sum(self.fps_history) / len(self.fps_history) if self.fps_history else 0,
            'detection_stats': self.detection_stats.copy(),
            'latencies': {}
        }
        
        for module, latencies in self.latency_stats.items():
            if latencies:
                summary['latencies'][module] = {
                    'avg': sum(latencies) / len(latencies),
                    'min': min(latencies),
                    'max': max(latencies)
                }
        
        return summary


# 全局性能收集器
metrics = MetricsCollector()
