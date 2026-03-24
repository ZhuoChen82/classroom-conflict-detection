"""
数据采集模块
音频和视频采集，带时间戳同步
"""
import cv2
import numpy as np
import pyaudio
import threading
import queue
import time
from collections import deque
from dataclasses import dataclass
from typing import Optional, List
from datetime import datetime

from .config import config
from .logger import logger, metrics


@dataclass
class AudioFrame:
    """音频帧数据结构"""
    data: np.ndarray
    timestamp: float
    volume: float


@dataclass
class VideoFrame:
    """视频帧数据结构"""
    frame: np.ndarray
    timestamp: float
    frame_number: int


@dataclass
class SyncedData:
    """同步后的音视频数据"""
    timestamp: float
    audio_data: Optional[np.ndarray]
    video_frames: List[np.ndarray]
    audio_volume: float


class AudioCapture:
    """
    音频采集类
    
    功能：
    - 实时音频采集
    - VAD（语音活动检测）
    - 音量计算
    - 带时间戳的缓冲管理
    """
    
    def __init__(self):
        self.sample_rate = config.get('audio.sample_rate', 16000)
        self.chunk_size = config.get('audio.chunk_size', 1024)
        self.channels = config.get('audio.channels', 1)
        self.vad_threshold = config.get('audio.vad_threshold', 0.02)
        self.buffer_seconds = config.get('audio.buffer_seconds', 2)
        
        self.audio = pyaudio.PyAudio()
        self.stream = None
        self.is_running = False
        
        # 缓冲队列
        buffer_size = int(self.sample_rate / self.chunk_size * self.buffer_seconds)
        self.buffer = deque(maxlen=buffer_size)
        self.lock = threading.Lock()
        
        # VAD状态
        self.is_speech = False
        self.speech_start_time = None
        
        logger.info(f"[AudioCapture] 初始化完成: {self.sample_rate}Hz, {self.channels}ch")
    
    def start(self):
        """启动音频采集"""
        try:
            self.stream = self.audio.open(
                format=pyaudio.paFloat32,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk_size,
                stream_callback=self._callback
            )
            self.is_running = True
            self.stream.start_stream()
            logger.info("[AudioCapture] 音频采集已启动")
        except Exception as e:
            logger.error(f"[AudioCapture] 启动失败: {e}")
            raise
    
    def _callback(self, in_data, frame_count, time_info, status):
        """音频采集回调"""
        audio_data = np.frombuffer(in_data, dtype=np.float32)
        timestamp = time.time()
        volume = np.sqrt(np.mean(audio_data**2))
        
        with self.lock:
            self.buffer.append(AudioFrame(audio_data, timestamp, volume))
        
        return (in_data, pyaudio.paContinue)
    
    def get_buffer(self, duration: float = None) -> Optional[np.ndarray]:
        """
        获取音频缓冲数据
        
        Args:
            duration: 需要的数据时长（秒），默认使用配置值
        
        Returns:
            拼接后的音频数据或None
        """
        if duration is None:
            duration = self.buffer_seconds
        
        with self.lock:
            if len(self.buffer) < 5:
                return None
            
            # 计算需要的帧数
            frames_needed = int(duration * self.sample_rate / self.chunk_size)
            if len(self.buffer) < frames_needed:
                frames_needed = len(self.buffer)
            
            # 获取最近的帧
            recent_frames = list(self.buffer)[-frames_needed:]
            
        # 合并数据
        return np.concatenate([f.data for f in recent_frames])
    
    def get_latest_volume(self) -> float:
        """获取最新音量"""
        with self.lock:
            if len(self.buffer) < 3:
                return 0.0
            return self.buffer[-1].volume
    
    def is_voice_active(self) -> bool:
        """检测是否有语音活动"""
        volume = self.get_latest_volume()
        return volume > self.vad_threshold
    
    def stop(self):
        """停止音频采集"""
        self.is_running = False
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        self.audio.terminate()
        logger.info("[AudioCapture] 音频采集已停止")


class VideoCapture:
    """
    视频采集类
    
    功能：
    - 实时视频采集
    - 帧缓冲管理
    - 基础运动检测
    """
    
    def __init__(self, source=0):
        self.source = source
        self.width = config.get('video.width', 640)
        self.height = config.get('video.height', 480)
        self.fps = config.get('video.fps', 30)
        self.buffer_frames = config.get('video.buffer_frames', 30)
        
        self.cap = None
        self.is_running = False
        self.frame_count = 0
        
        # 帧缓冲
        self.frame_buffer = deque(maxlen=self.buffer_frames)
        self.lock = threading.Lock()
        
        # 运动检测历史
        self.motion_history = deque(maxlen=10)
        
        logger.info(f"[VideoCapture] 初始化完成: {self.width}x{self.height}@{self.fps}fps")
    
    def start(self):
        """启动视频采集"""
        try:
            self.cap = cv2.VideoCapture(self.source)
            if not self.cap.isOpened():
                raise RuntimeError(f"无法打开视频源: {self.source}")
            
            # 设置参数
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            self.cap.set(cv2.CAP_PROP_FPS, self.fps)
            
            self.is_running = True
            logger.info(f"[VideoCapture] 视频采集已启动，源: {self.source}")
        except Exception as e:
            logger.error(f"[VideoCapture] 启动失败: {e}")
            raise
    
    def read(self) -> Optional[np.ndarray]:
        """
        读取一帧视频
        
        Returns:
            视频帧或None
        """
        if not self.cap or not self.cap.isOpened():
            return None
        
        ret, frame = self.cap.read()
        if not ret:
            return None
        
        # 调整尺寸
        if frame.shape[1] != self.width or frame.shape[0] != self.height:
            frame = cv2.resize(frame, (self.width, self.height))
        
        self.frame_count += 1
        
        with self.lock:
            self.frame_buffer.append(VideoFrame(
                frame=frame.copy(),
                timestamp=time.time(),
                frame_number=self.frame_count
            ))
        
        return frame
    
    def get_buffer(self, n_frames: int = None) -> List[np.ndarray]:
        """
        获取视频帧缓冲
        
        Args:
            n_frames: 需要的帧数
        
        Returns:
            帧列表
        """
        with self.lock:
            if n_frames is None:
                return [f.frame for f in self.frame_buffer]
            return [f.frame for f in list(self.frame_buffer)[-n_frames:]]
    
    def detect_motion(self, frame: np.ndarray) -> float:
        """
        检测运动强度
        
        Args:
            frame: 当前帧
        
        Returns:
            运动得分 (0-1)
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)
        
        if len(self.motion_history) == 0:
            self.motion_history.append(gray)
            return 0.0
        
        prev_gray = self.motion_history[-1]
        frame_diff = cv2.absdiff(prev_gray, gray)
        thresh = cv2.threshold(frame_diff, 25, 255, cv2.THRESH_BINARY)[1]
        
        # 计算运动比例
        motion_score = np.sum(thresh) / 255.0 / (gray.shape[0] * gray.shape[1])
        
        self.motion_history.append(gray)
        return min(motion_score * 10, 1.0)  # 归一化到0-1
    
    def stop(self):
        """停止视频采集"""
        self.is_running = False
        if self.cap:
            self.cap.release()
        logger.info("[VideoCapture] 视频采集已停止")


class DataSynchronizer:
    """
    数据同步器
    
    功能：
    - 对齐音视频时间戳
    - 提供同步后的数据窗口
    """
    
    def __init__(self, audio_capture: AudioCapture, video_capture: VideoCapture):
        self.audio = audio_capture
        self.video = video_capture
        self.time_window = config.get('detection.time_window_seconds', 3)
        
        logger.info(f"[DataSynchronizer] 初始化完成，时间窗口: {self.time_window}s")
    
    def get_synced_data(self) -> SyncedData:
        """
        获取同步后的音视频数据
        
        Returns:
            SyncedData对象
        """
        current_time = time.time()
        
        # 获取音频数据
        audio_data = self.audio.get_buffer(self.time_window)
        audio_volume = self.audio.get_latest_volume()
        
        # 获取视频帧
        video_frames = self.video.get_buffer()
        
        return SyncedData(
            timestamp=current_time,
            audio_data=audio_data,
            video_frames=video_frames,
            audio_volume=audio_volume
        )
