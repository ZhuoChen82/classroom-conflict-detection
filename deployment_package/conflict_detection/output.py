"""
输出模块
预警管理、UI渲染、数据保存
"""
import cv2
import numpy as np
import os
import json
from datetime import datetime
from typing import Optional, List, Dict
from dataclasses import asdict

from .config import config
from .logger import logger
from .analyzer import FusionResult


class AlertManager:
    """
    预警管理器
    
    功能：
    - 多渠道预警（控制台、文件、UI）
    - 预警历史管理
    - 截图保存
    """
    
    def __init__(self):
        self.alert_count = 0
        self.alert_history: List[Dict] = []
        self.save_alerts = config.get('output.save_alerts', True)
        self.alert_dir = config.get('output.alert_dir', 'alerts')
        
        if self.save_alerts:
            os.makedirs(self.alert_dir, exist_ok=True)
        
        logger.info(f"[AlertManager] 初始化完成，保存预警: {self.save_alerts}")
    
    def send(self, result: FusionResult, frame: Optional[np.ndarray] = None):
        """
        发送预警
        
        Args:
            result: 融合分析结果
            frame: 视频帧（可选）
        """
        self.alert_count += 1
        
        # 构建预警信息
        alert_info = {
            'id': self.alert_count,
            'timestamp': result.timestamp,
            'total_score': result.total_score,
            'threshold': result.threshold,
            'confidence': result.confidence,
            'risk_level': result.risk_level,
            'audio': {
                'text': result.audio_features.text,
                'volume_score': result.audio_features.volume_score,
                'keyword_score': result.audio_features.keyword_score,
            },
            'video': {
                'motion_score': result.video_features.motion_score,
                'people_count': result.video_features.people_count,
                'aggressive_posture': result.video_features.aggressive_posture,
            },
            'details': result.details
        }
        
        self.alert_history.append(alert_info)
        
        # 控制台输出
        self._print_alert(alert_info)
        
        # 保存截图
        if self.save_alerts and frame is not None:
            self._save_screenshot(frame, alert_info)
        
        # 保存日志
        logger.warning(f"[ALERT #{self.alert_count}] 冲突检测: {result.total_score}分, "
                      f"置信度: {result.confidence:.2%}, 级别: {result.risk_level}")
    
    def _print_alert(self, alert_info: Dict):
        """打印预警信息到控制台"""
        print("\n" + "=" * 60)
        print(f"🚨 【冲突预警 #{alert_info['id']}】")
        print(f"⏰ 时间: {alert_info['timestamp']}")
        print(f"📊 风险分数: {alert_info['total_score']}/{alert_info['threshold']}")
        print(f"🎯 置信度: {alert_info['confidence']:.2%}")
        print(f"⚠️  风险级别: {alert_info['risk_level'].upper()}")
        print(f"📝 识别文字: {alert_info['audio']['text'] or '(无)'}")
        print(f"📋 详细情况: {', '.join(alert_info['details'])}")
        print("=" * 60 + "\n")
    
    def _save_screenshot(self, frame: np.ndarray, alert_info: Dict):
        """保存预警截图"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"alert_{timestamp}_{alert_info['id']}.jpg"
            filepath = os.path.join(self.alert_dir, filename)
            
            # 添加信息到图片
            annotated_frame = self._annotate_frame(frame.copy(), alert_info)
            cv2.imwrite(filepath, annotated_frame)
            
            print(f"📷 截图已保存: {filepath}")
            
            # 同时保存JSON信息
            json_path = filepath.replace('.jpg', '.json')
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(alert_info, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            logger.error(f"[AlertManager] 保存截图失败: {e}")
    
    def _annotate_frame(self, frame: np.ndarray, alert_info: Dict) -> np.ndarray:
        """在帧上添加预警信息"""
        h, w = frame.shape[:2]
        
        # 添加半透明背景
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 120), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        # 添加文字
        cv2.putText(frame, f"ALERT #{alert_info['id']} - {alert_info['timestamp']}",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        cv2.putText(frame, f"Score: {alert_info['total_score']} | Level: {alert_info['risk_level'].upper()}",
                    (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.putText(frame, f"Text: {alert_info['audio']['text'][:50] if alert_info['audio']['text'] else '(None)'}",
                    (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # 添加红色边框
        cv2.rectangle(frame, (5, 5), (w-5, h-5), (0, 0, 255), 5)
        
        return frame
    
    def get_summary(self) -> Dict:
        """获取预警摘要"""
        return {
            'total_alerts': self.alert_count,
            'high_risk': sum(1 for a in self.alert_history if a['risk_level'] == 'high'),
            'medium_risk': sum(1 for a in self.alert_history if a['risk_level'] == 'medium'),
            'low_risk': sum(1 for a in self.alert_history if a['risk_level'] == 'low'),
        }


class UIRenderer:
    """
    UI渲染器
    
    功能：
    - 实时视频显示
    - 检测信息叠加
    - 状态可视化
    """
    
    def __init__(self):
        self.window_name = 'Conflict Detection System'
        self.show_display = config.get('output.display', True)
        self.width = config.get('video.width', 640)
        self.height = config.get('video.height', 480)
        
        # 颜色定义 (BGR)
        self.colors = {
            'green': (0, 255, 0),
            'yellow': (0, 255, 255),
            'red': (0, 0, 255),
            'white': (255, 255, 255),
            'black': (0, 0, 0),
            'cyan': (255, 255, 0),
        }
        
        if self.show_display:
            cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(self.window_name, self.width, self.height)
    
    def render(self, frame: np.ndarray, result: FusionResult, fps: float = 0) -> np.ndarray:
        """
        渲染UI
        
        Args:
            frame: 原始视频帧
            result: 融合分析结果
            fps: 当前FPS
        
        Returns:
            渲染后的帧
        """
        h, w = frame.shape[:2]
        
        # 绘制顶部信息栏
        frame = self._draw_header(frame, result, fps)
        
        # 绘制分数条
        frame = self._draw_score_bar(frame, result)
        
        # 绘制详细信息
        frame = self._draw_details(frame, result)
        
        # 绘制冲突警告
        if result.is_conflict:
            frame = self._draw_conflict_alert(frame)
        
        # 绘制底部状态栏
        frame = self._draw_footer(frame, result)
        
        return frame
    
    def _draw_header(self, frame: np.ndarray, result: FusionResult, fps: float) -> np.ndarray:
        """绘制顶部信息栏"""
        h, w = frame.shape[:2]
        
        # 半透明背景
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 40), self.colors['black'], -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        # 标题
        cv2.putText(frame, "Conflict Detection System",
                    (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, self.colors['white'], 2)
        
        # FPS
        if fps > 0:
            cv2.putText(frame, f"FPS: {fps:.1f}",
                        (w - 100, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.colors['cyan'], 1)
        
        return frame
    
    def _draw_score_bar(self, frame: np.ndarray, result: FusionResult) -> np.ndarray:
        """绘制风险分数条"""
        h, w = frame.shape[:2]
        
        # 分数条背景
        bar_x, bar_y = 10, 50
        bar_w, bar_h = w - 20, 25
        
        # 根据风险等级选择颜色
        score = result.total_score
        if score < 40:
            color = self.colors['green']
        elif score < result.threshold:
            color = self.colors['yellow']
        else:
            color = self.colors['red']
        
        # 背景
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h), (50, 50, 50), -1)
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h), self.colors['white'], 1)
        
        # 进度条
        fill_w = int(bar_w * min(score, 100) / 100)
        cv2.rectangle(frame, (bar_x, bar_y), (bar_x + fill_w, bar_y + bar_h), color, -1)
        
        # 文字
        text = f"Risk Score: {score}/{result.threshold}"
        cv2.putText(frame, text, (bar_x + 5, bar_y + 18),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.colors['white'], 2)
        
        return frame
    
    def _draw_details(self, frame: np.ndarray, result: FusionResult) -> np.ndarray:
        """绘制详细信息"""
        h, w = frame.shape[:2]
        
        # 信息面板
        panel_x, panel_y = 10, 85
        line_height = 22
        
        # 背景
        overlay = frame.copy()
        cv2.rectangle(overlay, (panel_x, panel_y), (panel_x + 300, panel_y + 140), self.colors['black'], -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
        
        # 音频信息
        audio = result.audio_features
        y = panel_y + 20
        cv2.putText(frame, f"Audio: {audio.volume_score}pts | Vol:{audio.volume:.3f}",
                    (panel_x + 5, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.colors['cyan'], 1)
        
        y += line_height
        text = audio.text[:35] + "..." if len(audio.text) > 35 else audio.text
        cv2.putText(frame, f"Text: {text or '(none)'}",
                    (panel_x + 5, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.colors['white'], 1)
        
        # 视频信息
        video = result.video_features
        y += line_height + 5
        cv2.putText(frame, f"Video: {video.motion_score}pts | Motion:{video.motion_level:.2f}",
                    (panel_x + 5, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.colors['cyan'], 1)
        
        y += line_height
        cv2.putText(frame, f"People: {video.people_count} | Aggressive: {video.aggressive_posture}",
                    (panel_x + 5, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.colors['white'], 1)
        
        # 风险级别
        y += line_height + 5
        level_colors = {
            'low': self.colors['green'],
            'medium': self.colors['yellow'],
            'high': self.colors['red']
        }
        level_text = f"Risk Level: {result.risk_level.upper()}"
        cv2.putText(frame, level_text, (panel_x + 5, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, level_colors.get(result.risk_level, self.colors['white']), 2)
        
        return frame
    
    def _draw_conflict_alert(self, frame: np.ndarray) -> np.ndarray:
        """绘制冲突警告"""
        h, w = frame.shape[:2]
        
        # 中央警告
        text = "!!! CONFLICT DETECTED !!!"
        text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 1.2, 3)[0]
        text_x = (w - text_size[0]) // 2
        text_y = h // 2
        
        # 闪烁效果
        import time
        alpha = 0.5 + 0.3 * (time.time() % 1 > 0.5)
        
        overlay = frame.copy()
        cv2.putText(overlay, text, (text_x, text_y),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, self.colors['red'], 3)
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
        
        # 红色边框
        cv2.rectangle(frame, (5, 5), (w - 5, h - 5), self.colors['red'], 8)
        
        return frame
    
    def _draw_footer(self, frame: np.ndarray, result: FusionResult) -> np.ndarray:
        """绘制底部状态栏"""
        h, w = frame.shape[:2]
        
        # 背景
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, h - 30), (w, h), self.colors['black'], -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        # 操作提示
        cv2.putText(frame, "[Q]Quit [S]Screenshot [R]Reset",
                    (10, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.colors['white'], 1)
        
        # 置信度
        cv2.putText(frame, f"Confidence: {result.confidence:.1%}",
                    (w - 150, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.colors['cyan'], 1)
        
        return frame
    
    def show(self, frame: np.ndarray):
        """显示帧"""
        if self.show_display:
            cv2.imshow(self.window_name, frame)
    
    def get_key(self, timeout: int = 1) -> int:
        """获取按键"""
        if self.show_display:
            return cv2.waitKey(timeout) & 0xFF
        return 255
    
    def close(self):
        """关闭窗口"""
        if self.show_display:
            cv2.destroyAllWindows()
