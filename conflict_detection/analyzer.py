"""
分析模块
音频分析、视频分析、融合决策
"""
import numpy as np
import cv2
import time
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from collections import deque

from .config import config, CONFLICT_KEYWORDS
from .logger import logger, metrics


@dataclass
class AudioFeatures:
    """音频特征"""
    volume: float = 0.0
    volume_score: int = 0
    keyword_score: int = 0
    emotion_hint: str = 'normal'
    text: str = ''
    is_speech: bool = False
    total_score: int = 0


@dataclass  
class VideoFeatures:
    """视频特征"""
    motion_score: int = 0
    motion_level: float = 0.0
    people_count: int = 0
    aggressive_posture: bool = False
    interaction_detected: bool = False
    total_score: int = 0


@dataclass
class FusionResult:
    """融合结果"""
    timestamp: str = ''
    total_score: int = 0
    threshold: int = 60
    is_conflict: bool = False
    confidence: float = 0.0
    audio_features: AudioFeatures = field(default_factory=AudioFeatures)
    video_features: VideoFeatures = field(default_factory=VideoFeatures)
    details: List[str] = field(default_factory=list)
    risk_level: str = 'low'  # low, medium, high


class AudioAnalyzer:
    """
    音频分析器
    
    功能：
    - 音量检测
    - 关键词检测（支持Whisper）
    - 情绪识别
    """
    
    def __init__(self):
        self.enable_whisper = config.get('audio.enable_whisper', False)
        self.vad_threshold = config.get('audio.vad_threshold', 0.02)
        self.sample_rate = config.get('audio.sample_rate', 16000)
        
        self.whisper_model = None
        self.whisper_loaded = False
        
        # 加载Whisper（如果启用）
        if self.enable_whisper:
            self._load_whisper()
        
        # 历史音量用于趋势分析
        self.volume_history = deque(maxlen=20)
        
        # 初始化繁简转换器
        self._init_chinese_converter()
        
        logger.info(f"[AudioAnalyzer] 初始化完成 (Whisper: {self.enable_whisper})")
    
    def _init_chinese_converter(self):
        """初始化中文繁简转换器"""
        self.opencc_available = False
        self.converter = None
        try:
            import opencc
            self.converter = opencc.OpenCC('t2s')  # 繁体转简体
            self.opencc_available = True
            logger.info("[AudioAnalyzer] 已加载OpenCC繁简转换器")
        except ImportError:
            logger.warning("[AudioAnalyzer] OpenCC未安装，使用备用繁简转换")
    
    def _to_simplified_chinese(self, text: str) -> str:
        """
        将文本转换为简体中文
        
        Args:
            text: 输入文本（可能是繁体）
        
        Returns:
            简体中文文本
        """
        if not text:
            return text
        
        # 方法1: 使用OpenCC（最准确）
        if self.opencc_available and self.converter:
            try:
                return self.converter.convert(text)
            except Exception as e:
                logger.debug(f"[AudioAnalyzer] OpenCC转换失败: {e}")
        
        # 方法2: 简单字符映射（常用繁简字）
        traditional_chars = '救殺別動媽罵滾混蛋傻逼吵啊哇呀喂'
        simplified_chars = '救杀别动妈骂滚混蛋傻逼吵啊哇呀喂'
        
        result = text
        for trad, simp in zip(traditional_chars, simplified_chars):
            result = result.replace(trad, simp)
        
        return result
    
    def _load_whisper(self):
        """加载Whisper模型"""
        try:
            import whisper
            model_name = config.get('audio.whisper_model', 'base')
            logger.info(f"[AudioAnalyzer] 正在加载Whisper模型: {model_name}")
            self.whisper_model = whisper.load_model(model_name)
            self.whisper_loaded = True
            logger.info("[AudioAnalyzer] Whisper模型加载完成")
        except Exception as e:
            logger.error(f"[AudioAnalyzer] Whisper加载失败: {e}")
            self.enable_whisper = False
    
    def analyze(self, audio_data: Optional[np.ndarray]) -> AudioFeatures:
        """
        分析音频数据
        
        Args:
            audio_data: 音频数据
        
        Returns:
            AudioFeatures对象
        """
        features = AudioFeatures()
        
        if audio_data is None or len(audio_data) < 1000:
            return features
        
        start_time = time.time()
        
        # 音量检测
        volume = np.sqrt(np.mean(audio_data**2))
        features.volume = volume
        features.volume_score = min(int(volume * 500), 40)
        features.is_speech = volume > self.vad_threshold
        
        self.volume_history.append(volume)
        
        # 音量趋势分析（检测突然增大）
        if len(self.volume_history) >= 5:
            recent_avg = np.mean(list(self.volume_history)[-5:])
            previous_avg = np.mean(list(self.volume_history)[:-5]) if len(self.volume_history) > 5 else recent_avg
            
            if recent_avg > previous_avg * 2 and recent_avg > self.vad_threshold:
                features.emotion_hint = 'excited'
                features.volume_score += 10
        
        # 如果音量大且启用了Whisper，进行语音识别
        if self.enable_whisper and self.whisper_loaded:
            if features.is_speech:
                self._analyze_speech(audio_data, features)
            else:
                logger.debug(f"[AudioAnalyzer] 音量太低({volume:.4f} < {self.vad_threshold})，跳过语音识别")
        elif self.enable_whisper and not self.whisper_loaded:
            logger.warning("[AudioAnalyzer] Whisper未加载，无法识别语音")
        
        # 计算总分
        features.total_score = features.volume_score + features.keyword_score
        
        # 记录延迟
        latency = (time.time() - start_time) * 1000
        metrics.record_latency('audio', latency)
        
        return features
    
    def _analyze_speech(self, audio_data: np.ndarray, features: AudioFeatures):
        """分析语音内容"""
        try:
            import wave
            import tempfile
            import os
            
            logger.debug(f"[AudioAnalyzer] 开始语音识别，音频长度: {len(audio_data)}")
            
            # 创建临时文件
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
                temp_path = tmp.name
            
            logger.debug(f"[AudioAnalyzer] 临时文件: {temp_path}")
            
            # 保存音频
            audio_int16 = (audio_data * 32767).astype(np.int16)
            with wave.open(temp_path, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(self.sample_rate)
                wf.writeframes(audio_int16.tobytes())
            
            logger.debug(f"[AudioAnalyzer] 音频已保存，开始识别...")
            
            # 识别 - 使用优化参数确保简体中文和准确性
            result = self.whisper_model.transcribe(
                temp_path, 
                language='zh', 
                fp16=False,
                initial_prompt='以下是普通话的句子，请使用简体中文输出：',
                condition_on_previous_text=False,  # 减少上下文依赖，提高单句准确性
                temperature=0.0,  # 降低随机性，提高确定性
                compression_ratio_threshold=2.4,  # 过滤重复内容
                no_speech_threshold=0.6  # 降低无语音阈值，提高短句识别率
            )
            
            # 后处理：确保转换为简体中文
            features.text = self._to_simplified_chinese(result['text'])
            
            logger.info(f"[AudioAnalyzer] 语音识别结果: '{features.text}'")
            
            # 关键词检测
            if features.text.strip():
                text_lower = features.text.lower()
                logger.debug(f"[AudioAnalyzer] 关键词检测: {text_lower}")
                
                for level, keywords in CONFLICT_KEYWORDS.items():
                    for keyword in keywords:
                        if keyword in text_lower:
                            if level == 'high':
                                features.keyword_score += 20
                                logger.info(f"[AudioAnalyzer] 检测到高风险词: {keyword}")
                            elif level == 'medium':
                                features.keyword_score += 10
                                logger.info(f"[AudioAnalyzer] 检测到中风险词: {keyword}")
                            else:
                                features.keyword_score += 5
                                logger.info(f"[AudioAnalyzer] 检测到低风险词: {keyword}")
                
                features.keyword_score = min(features.keyword_score, 50)
            
            # 清理临时文件
            os.unlink(temp_path)
            
        except Exception as e:
            logger.error(f"[AudioAnalyzer] 语音识别错误: {e}")
            import traceback
            logger.error(traceback.format_exc())


class VideoAnalyzer:
    """
    视频分析器
    
    功能：
    - 运动检测
    - 人体检测（简化版）
    - 姿态估计
    """
    
    def __init__(self):
        self.width = config.get('video.width', 640)
        self.height = config.get('video.height', 480)
        self.motion_threshold = config.get('detection.motion_threshold', 15)
        
        # 背景减除器（用于更稳定的运动检测）
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=100, varThreshold=25, detectShadows=False
        )
        
        # HOG人体检测器
        self.hog = cv2.HOGDescriptor()
        self.hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
        
        # 历史记录
        self.motion_history = deque(maxlen=10)
        self.people_history = deque(maxlen=10)
        
        logger.info("[VideoAnalyzer] 初始化完成")
    
    def analyze(self, frames: List[np.ndarray]) -> VideoFeatures:
        """
        分析视频帧
        
        Args:
            frames: 视频帧列表
        
        Returns:
            VideoFeatures对象
        """
        features = VideoFeatures()
        
        if len(frames) < 2:
            return features
        
        start_time = time.time()
        
        latest_frame = frames[-1]
        
        # 1. 运动检测
        motion_score, motion_level = self._analyze_motion(frames)
        features.motion_score = motion_score
        features.motion_level = motion_level
        
        # 2. 人体检测
        people_count = self._detect_people(latest_frame)
        features.people_count = people_count
        
        # 3. 姿态/动作分析
        aggressive = self._detect_aggressive_motion(frames, motion_level)
        features.aggressive_posture = aggressive
        
        # 4. 交互检测（多人间距离变化）
        interaction = self._detect_interaction(frames)
        features.interaction_detected = interaction
        
        # 计算总分
        features.total_score = features.motion_score
        if features.aggressive_posture:
            features.total_score += 20
        if features.interaction_detected and features.people_count >= 2:
            features.total_score += 15
        
        # 记录延迟
        latency = (time.time() - start_time) * 1000
        metrics.record_latency('video', latency)
        
        return features
    
    def _analyze_motion(self, frames: List[np.ndarray]) -> Tuple[int, float]:
        """
        分析运动强度
        
        Returns:
            (运动得分, 原始运动水平)
        """
        if len(frames) < 2:
            return 0, 0.0
        
        # 使用背景减除
        latest = frames[-1]
        fg_mask = self.bg_subtractor.apply(latest)
        
        # 计算运动比例
        motion_pixels = np.sum(fg_mask > 0)
        total_pixels = fg_mask.shape[0] * fg_mask.shape[1]
        motion_ratio = motion_pixels / total_pixels
        
        # 帧间差分补充
        if len(frames) >= 2:
            prev_gray = cv2.cvtColor(frames[-2], cv2.COLOR_BGR2GRAY)
            curr_gray = cv2.cvtColor(latest, cv2.COLOR_BGR2GRAY)
            diff = cv2.absdiff(prev_gray, curr_gray)
            frame_diff_score = np.mean(diff)
        else:
            frame_diff_score = 0
        
        # 综合运动得分
        motion_level = max(motion_ratio * 100, frame_diff_score / 5)
        motion_score = min(int(motion_level / 2), 30)
        
        self.motion_history.append(motion_level)
        
        return motion_score, motion_level
    
    def _detect_people(self, frame: np.ndarray) -> int:
        """
        检测人数（使用HOG）
        
        Returns:
            检测到的人数
        """
        try:
            # 缩小图像以提高速度
            scale = 0.5
            small_frame = cv2.resize(frame, None, fx=scale, fy=scale)
            
            # 检测
            boxes, weights = self.hog.detectMultiScale(
                small_frame, 
                winStride=(8, 8),
                padding=(4, 4),
                scale=1.05
            )
            
            count = len(boxes)
            self.people_history.append(count)
            
            return count
        except Exception as e:
            return 0
    
    def _detect_aggressive_motion(self, frames: List[np.ndarray], motion_level: float) -> bool:
        """
        检测激烈动作
        
        通过分析运动的方向一致性和幅度
        """
        if len(self.motion_history) < 5:
            return False
        
        # 检测运动突变
        recent_motions = list(self.motion_history)[-5:]
        avg_motion = np.mean(recent_motions)
        max_motion = max(recent_motions)
        
        # 运动水平突然增大且超过阈值
        if max_motion > avg_motion * 1.5 and motion_level > 30:
            return True
        
        # 持续高强度运动
        if motion_level > 50 and avg_motion > 30:
            return True
        
        return False
    
    def _detect_interaction(self, frames: List[np.ndarray]) -> bool:
        """
        检测人际交互
        
        通过分析帧间变化的模式
        """
        if len(frames) < 5 or len(self.people_history) < 5:
            return False
        
        # 如果有多人且运动强烈，可能是交互
        people_count = np.mean(list(self.people_history)[-5:])
        motion_level = np.mean(list(self.motion_history)[-5:]) if self.motion_history else 0
        
        return people_count >= 1.5 and motion_level > 20


class FusionAnalyzer:
    """
    融合分析器
    
    功能：
    - 多模态特征融合
    - 时序建模
    - 冲突分类
    """
    
    def __init__(self):
        self.threshold = config.get('detection.conflict_threshold', 60)
        self.cooldown = config.get('detection.alert_cooldown_seconds', 5)
        self.temporal_window = config.get('detection.temporal_window', 5)
        
        # 历史结果
        self.history = deque(maxlen=self.temporal_window)
        self.last_alert_time = 0
        
        # 权重
        self.keyword_weight = config.get('detection.keyword_weight', 1.5)
        self.motion_weight = config.get('detection.motion_weight', 1.0)
        
        logger.info(f"[FusionAnalyzer] 初始化完成，阈值: {self.threshold}")
    
    def analyze(self, audio_features: AudioFeatures, video_features: VideoFeatures) -> FusionResult:
        """
        融合音视频特征进行决策
        
        Args:
            audio_features: 音频特征
            video_features: 视频特征
        
        Returns:
            FusionResult对象
        """
        start_time = time.time()
        
        result = FusionResult()
        result.timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
        result.threshold = self.threshold
        result.audio_features = audio_features
        result.video_features = video_features
        
        # 1. 基础分数计算
        audio_score = audio_features.total_score
        video_score = video_features.total_score
        
        # 2. 应用权重
        if audio_features.keyword_score > 0:
            audio_score = int(audio_features.volume_score + 
                            audio_features.keyword_score * self.keyword_weight)
        
        video_score = int(video_score * self.motion_weight)
        
        # 3. 多模态协同增强
        total_score = audio_score + video_score
        
        # 关键词 + 剧烈运动 = 高风险
        if audio_features.keyword_score > 15 and video_features.motion_score > 15:
            total_score += 25
            result.details.append("关键词+剧烈运动组合")
        
        # 多人 + 大音量 = 风险
        if video_features.people_count >= 2 and audio_features.volume_score > 25:
            total_score += 15
            result.details.append("多人场景音量异常")
        
        # 4. 时序分析（检测持续性冲突）
        self.history.append({
            'audio': audio_score,
            'video': video_score,
            'total': total_score
        })
        
        if len(self.history) >= 3:
            temporal_score = self._temporal_analysis()
            total_score = int(total_score * 0.7 + temporal_score * 0.3)
        
        result.total_score = min(total_score, 100)
        
        # 5. 风险等级判断
        if result.total_score >= 80:
            result.risk_level = 'high'
        elif result.total_score >= 50:
            result.risk_level = 'medium'
        else:
            result.risk_level = 'low'
        
        # 6. 决策
        now = time.time()
        can_alert = (now - self.last_alert_time) > self.cooldown
        
        result.is_conflict = (result.total_score >= self.threshold) and can_alert
        result.confidence = min(result.total_score / self.threshold, 1.0)
        
        if result.is_conflict:
            self.last_alert_time = now
            metrics.record_detection(is_conflict=True, alert_sent=True)
        else:
            metrics.record_detection(is_conflict=result.total_score >= self.threshold)
        
        # 7. 生成详细说明
        self._generate_details(result)
        
        # 记录延迟
        latency = (time.time() - start_time) * 1000
        metrics.record_latency('fusion', latency)
        
        return result
    
    def _temporal_analysis(self) -> int:
        """
        时序分析
        
        分析最近几帧的分数趋势
        """
        if len(self.history) < 3:
            return 0
        
        recent = list(self.history)[-3:]
        scores = [r['total'] for r in recent]
        
        # 检测上升趋势
        trend = scores[-1] - scores[0]
        
        # 如果分数持续上升，增加权重
        if trend > 10 and all(scores[i] <= scores[i+1] for i in range(len(scores)-1)):
            return int(np.mean(scores) + 10)
        
        return int(np.mean(scores))
    
    def _generate_details(self, result: FusionResult):
        """生成详细说明"""
        audio = result.audio_features
        video = result.video_features
        
        if audio.volume_score > 20:
            result.details.append(f"音量过高({audio.volume_score}分)")
        
        if audio.keyword_score > 0:
            result.details.append(f"检测到冲突关键词({audio.keyword_score}分)")
        
        if video.motion_score > 15:
            result.details.append(f"画面剧烈运动({video.motion_score}分)")
        
        if video.people_count > 0:
            result.details.append(f"检测到{video.people_count}人")
        
        if video.aggressive_posture:
            result.details.append("疑似激烈动作")
        
        if video.interaction_detected:
            result.details.append("检测到交互行为")
        
        if not result.details:
            result.details.append("正常")
