"""
音频分析模块 V2 - 优化版
重点改进语音识别准确性
"""
import numpy as np
import time
import re
from typing import Optional, List
from collections import deque
from difflib import SequenceMatcher

from .config import config, CONFLICT_KEYWORDS
from .logger import logger, metrics
from .analyzer import AudioFeatures  # 导入原AudioFeatures类


class AudioAnalyzerV2:
    """
    音频分析器 V2
    
    改进点：
    1. 音频预处理（降噪、归一化）
    2. 更准确的Whisper参数
    3. 模糊关键词匹配
    4. 支持更大的模型
    """
    
    def __init__(self):
        self.enable_whisper = config.get('audio.enable_whisper', False)
        self.vad_threshold = config.get('audio.vad_threshold', 0.01)  # 降低阈值
        self.sample_rate = config.get('audio.sample_rate', 16000)
        self.buffer_seconds = config.get('audio.buffer_seconds', 3)
        
        self.whisper_model = None
        self.whisper_loaded = False
        
        # 加载Whisper
        if self.enable_whisper:
            self._load_whisper()
        
        # 历史音量
        self.volume_history = deque(maxlen=30)
        
        # 识别历史（用于去重）
        self.text_history = deque(maxlen=5)
        
        # 初始化繁简转换
        self._init_converter()
        
        logger.info(f"[AudioAnalyzerV2] 初始化完成 (Whisper: {self.enable_whisper})")
    
    def _load_whisper(self):
        """加载Whisper模型 - 使用更好的模型"""
        try:
            import whisper
            # 使用small模型比base更准确，如果电脑性能好
            model_name = config.get('audio.whisper_model', 'base')
            logger.info(f"[AudioAnalyzerV2] 正在加载Whisper模型: {model_name}")
            
            self.whisper_model = whisper.load_model(model_name)
            self.whisper_loaded = True
            logger.info(f"[AudioAnalyzerV2] Whisper模型加载完成: {model_name}")
            
        except Exception as e:
            logger.error(f"[AudioAnalyzerV2] Whisper加载失败: {e}")
            self.enable_whisper = False
    
    def _init_converter(self):
        """初始化繁简转换器"""
        self.opencc_available = False
        self.converter = None
        try:
            import opencc
            self.converter = opencc.OpenCC('t2s')
            self.opencc_available = True
            logger.info("[AudioAnalyzerV2] OpenCC已加载")
        except ImportError:
            logger.warning("[AudioAnalyzerV2] OpenCC未安装")
    
    def analyze(self, audio_data: Optional[np.ndarray]) -> AudioFeatures:
        """
        分析音频数据 - V2优化版
        
        Returns:
            AudioFeatures: 音频特征对象（与原版本兼容）
        """
        # 创建特征对象（与原版本兼容）
        features = AudioFeatures()
        
        if audio_data is None or len(audio_data) < 1000:
            return features
        
        start_time = time.time()
        
        # 1. 音频预处理
        audio_data = self._preprocess_audio(audio_data)
        
        # 2. 音量检测
        volume = self._calculate_volume(audio_data)
        features.volume = volume
        features.volume_score = min(int(volume * 400), 35)
        features.is_speech = volume > self.vad_threshold
        
        self.volume_history.append(volume)
        
        # 3. 语音识别
        if self.enable_whisper and self.whisper_loaded and volume > self.vad_threshold * 0.5:
            text = self._recognize_speech(audio_data)
            if text:
                features.text = text
                # 检测关键词
                features.keyword_score = self._detect_keywords_fuzzy(text)
                
                # 情绪检测
                if any(w in text for w in ['啊', '呀', '哇', '救命']):
                    features.emotion_hint = 'excited'
                    features.volume_score += 5
        
        # 4. 计算总分
        features.total_score = features.volume_score + features.keyword_score
        
        # 5. 记录延迟
        latency = (time.time() - start_time) * 1000
        metrics.record_latency('audio', latency)
        
        return features
    
    def _preprocess_audio(self, audio_data: np.ndarray) -> np.ndarray:
        """
        音频预处理
        - 归一化
        - 简单的噪声门限
        """
        # 归一化
        max_val = np.max(np.abs(audio_data))
        if max_val > 0:
            audio_data = audio_data / max_val * 0.8
        
        # 简单的噪声抑制（门限）
        noise_gate = 0.005
        audio_data = np.where(np.abs(audio_data) < noise_gate, 0, audio_data)
        
        return audio_data
    
    def _calculate_volume(self, audio_data: np.ndarray) -> float:
        """计算音量 - 使用RMS"""
        return np.sqrt(np.mean(audio_data ** 2))
    
    def _recognize_speech(self, audio_data: np.ndarray) -> str:
        """
        语音识别 - 使用优化参数
        """
        try:
            import wave
            import tempfile
            import os
            
            # 保存音频
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
                temp_path = tmp.name
            
            audio_int16 = (audio_data * 32767).astype(np.int16)
            with wave.open(temp_path, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(self.sample_rate)
                wf.writeframes(audio_int16.tobytes())
            
            # 优化参数 - 修复prompt问题
            whisper_result = self.whisper_model.transcribe(
                temp_path,
                language='zh',
                fp16=False,
                # 移除initial_prompt避免被识别为内容
                condition_on_previous_text=False,  # 禁用上下文避免重复
                temperature=0.0,
                compression_ratio_threshold=2.4,
                no_speech_threshold=0.3,
                logprob_threshold=-1.0,
            )
            
            text = whisper_result['text'].strip()
            
            # 繁简转换
            text = self._to_simplified(text)
            
            # 清理文本
            text = self._clean_text(text)
            
            # 去重检查
            if text and text not in self.text_history:
                self.text_history.append(text)
                logger.info(f"[AudioAnalyzerV2] 识别: '{text}'")
            
            # 清理临时文件
            os.unlink(temp_path)
            
            return text
            
        except Exception as e:
            logger.error(f"[AudioAnalyzerV2] 识别错误: {e}")
            return ''
    
    def _to_simplified(self, text: str) -> str:
        """繁体转简体"""
        if not text:
            return text
        
        if self.opencc_available and self.converter:
            try:
                return self.converter.convert(text)
            except:
                pass
        
        # 备用映射
        trad = '救殺別動媽罵滾混蛋傻逼吵啊哇呀喂打'
        simp = '救杀别动妈骂滚混蛋傻逼吵啊哇呀喂打'
        for t, s in zip(trad, simp):
            text = text.replace(t, s)
        
        return text
    
    def _clean_text(self, text: str) -> str:
        """清理识别文本"""
        # 移除常见误识别字符
        text = re.sub(r'[\s\n\r]+', '', text)  # 移除空白
        text = re.sub(r'[,.?!。，？！]+', '', text)  # 移除标点
        return text.strip()
    
    def _detect_keywords_fuzzy(self, text: str) -> int:
        """
        模糊关键词检测
        支持相似音、部分匹配
        """
        if not text:
            return 0
        
        score = 0
        text_lower = text.lower()
        
        # 精确匹配
        for level, keywords in CONFLICT_KEYWORDS.items():
            for keyword in keywords:
                if keyword in text_lower:
                    if level == 'high':
                        score += 25
                        logger.info(f"[AudioAnalyzerV2] 精确匹配高风险词: {keyword}")
                    elif level == 'medium':
                        score += 15
                    else:
                        score += 5
        
        # 模糊匹配（相似度>0.6）
        all_keywords = []
        for keywords in CONFLICT_KEYWORDS.values():
            all_keywords.extend(keywords)
        
        for keyword in all_keywords:
            # 检查是否包含相似词
            for i in range(len(text_lower) - len(keyword) + 2):
                chunk = text_lower[i:i+len(keyword)+1]
                similarity = SequenceMatcher(None, keyword, chunk).ratio()
                if similarity > 0.7 and similarity < 1.0:  # 相似但不完全相同
                    score += 10
                    logger.info(f"[AudioAnalyzerV2] 模糊匹配: {chunk} ~ {keyword}")
                    break
        
        return min(score, 50)
