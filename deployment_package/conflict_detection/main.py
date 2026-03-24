"""
教室冲突检测系统 - 优化版主程序
"""
import sys
import os
import time
import threading
from datetime import datetime

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from conflict_detection import (
    config, logger, metrics,
    AudioCapture, VideoCapture, DataSynchronizer,
    AudioAnalyzer, AudioAnalyzerV2, VideoAnalyzer, FusionAnalyzer,
    AlertManager, UIRenderer
)


class ConflictDetectionSystem:
    """
    冲突检测系统主类
    
    架构：
    1. 数据采集层：音频/视频采集 + 时间同步
    2. 分析层：音频分析 + 视频分析 + 融合决策
    3. 输出层：预警管理 + UI渲染
    """
    
    def __init__(self):
        logger.info("=" * 60)
        logger.info("初始化教室冲突检测系统 v2.0")
        logger.info("=" * 60)
        
        # 初始化组件
        self._init_components()
        
        # 状态管理
        self.running = False
        self.frame_count = 0
        self.last_fps_time = time.time()
        self.current_fps = 0
        
        # 最新分析结果
        self.latest_audio_features = None
        self.latest_video_features = None
        self.latest_fusion_result = None
        
        logger.info("[System] 系统初始化完成")
    
    def _init_components(self):
        """初始化系统组件"""
        try:
            # 数据采集
            self.audio_capture = AudioCapture()
            self.video_capture = VideoCapture(source=0)
            self.synchronizer = DataSynchronizer(self.audio_capture, self.video_capture)
            
            # 分析器 - 使用V2版本的音频分析器（更准确）
            use_v2 = config.get('audio.use_v2_analyzer', True)
            if use_v2:
                self.audio_analyzer = AudioAnalyzerV2()
                logger.info("[System] 使用音频分析器V2（高精度版）")
            else:
                self.audio_analyzer = AudioAnalyzer()
                logger.info("[System] 使用音频分析器V1（标准版）")
            self.video_analyzer = VideoAnalyzer()
            self.fusion_analyzer = FusionAnalyzer()
            
            # 输出
            self.alert_manager = AlertManager()
            self.ui_renderer = UIRenderer()
            
        except Exception as e:
            logger.error(f"[System] 组件初始化失败: {e}")
            raise
    
    def start(self):
        """启动系统"""
        logger.info("[System] 正在启动系统...")
        
        try:
            # 启动采集
            self.audio_capture.start()
            self.video_capture.start()
            self.running = True
            
            # 启动音频分析线程
            self.audio_thread = threading.Thread(target=self._audio_analysis_loop, daemon=True)
            self.audio_thread.start()
            
            # 显示启动信息
            self._print_startup_info()
            
            # 进入主循环
            self._main_loop()
            
        except KeyboardInterrupt:
            logger.info("[System] 收到中断信号")
        except Exception as e:
            logger.error(f"[System] 运行时错误: {e}", exc_info=True)
        finally:
            self.stop()
    
    def _print_startup_info(self):
        """打印启动信息"""
        print("\n" + "=" * 60)
        print("  教室冲突检测系统 - 优化版 v2.0")
        print("=" * 60)
        print(f"配置:")
        print(f"  - 冲突阈值: {config.get('detection.conflict_threshold')}")
        print(f"  - 预警冷却: {config.get('detection.alert_cooldown_seconds')}s")
        print(f"  - 音频Whisper: {config.get('audio.enable_whisper')}")
        print(f"  - 视频分辨率: {config.get('video.width')}x{config.get('video.height')}")
        print("\n操作说明:")
        print("  - 按 'q' 退出")
        print("  - 按 's' 手动截图")
        print("  - 按 'r' 重置统计")
        print("  - 对着摄像头/麦克风说话测试")
        print("=" * 60 + "\n")
    
    def _audio_analysis_loop(self):
        """音频分析线程"""
        logger.info("[AudioThread] 音频分析线程已启动")
        
        while self.running:
            try:
                time.sleep(0.2)  # 5次/秒
                
                # 获取音频数据
                audio_data = self.audio_capture.get_buffer()
                
                # 分析
                if audio_data is not None:
                    features = self.audio_analyzer.analyze(audio_data)
                    self.latest_audio_features = features
                    
            except Exception as e:
                logger.error(f"[AudioThread] 分析错误: {e}")
    
    def _main_loop(self):
        """主循环"""
        logger.info("[System] 进入主循环")
        
        analysis_interval = config.get('video.analysis_interval', 5)
        
        while self.running:
            # 读取视频帧
            frame = self.video_capture.read()
            if frame is None:
                time.sleep(0.001)
                continue
            
            self.frame_count += 1
            
            # 计算FPS
            self._update_fps()
            
            # 视频分析（按间隔）
            if self.frame_count % analysis_interval == 0:
                self._perform_analysis()
            
            # 融合决策（如果已有分析结果）
            if self.latest_audio_features and self.latest_video_features:
                result = self.fusion_analyzer.analyze(
                    self.latest_audio_features,
                    self.latest_video_features
                )
                self.latest_fusion_result = result
                
                # 触发预警
                if result.is_conflict:
                    self.alert_manager.send(result, frame)
            else:
                # 使用默认结果
                result = self._create_default_result()
            
            # 渲染UI
            rendered_frame = self.ui_renderer.render(frame, result, self.current_fps)
            self.ui_renderer.show(rendered_frame)
            
            # 记录帧
            metrics.record_frame()
            
            # 处理按键
            self._handle_key()
    
    def _update_fps(self):
        """更新FPS统计"""
        now = time.time()
        elapsed = now - self.last_fps_time
        
        if elapsed >= 1.0:
            self.current_fps = self.frame_count / elapsed
            self.frame_count = 0
            self.last_fps_time = now
    
    def _perform_analysis(self):
        """执行视频分析"""
        try:
            # 获取视频帧缓冲
            video_frames = self.video_capture.get_buffer()
            
            # 分析
            if len(video_frames) >= 2:
                features = self.video_analyzer.analyze(video_frames)
                self.latest_video_features = features
                
        except Exception as e:
            logger.error(f"[VideoAnalysis] 分析错误: {e}")
    
    def _create_default_result(self):
        """创建默认结果"""
        from conflict_detection.analyzer import FusionResult, AudioFeatures, VideoFeatures
        
        result = FusionResult()
        result.timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        result.threshold = config.get('detection.conflict_threshold', 60)
        
        if self.latest_audio_features:
            result.audio_features = self.latest_audio_features
        else:
            result.audio_features = AudioFeatures()
        
        if self.latest_video_features:
            result.video_features = self.latest_video_features
        else:
            result.video_features = VideoFeatures()
        
        return result
    
    def _handle_key(self):
        """处理按键输入"""
        key = self.ui_renderer.get_key(1)
        
        if key == ord('q'):
            logger.info("[System] 用户请求退出")
            self.running = False
        
        elif key == ord('s'):
            # 手动截图
            frame = self.video_capture.read()
            if frame:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"screenshot_{timestamp}.jpg"
                cv2.imwrite(filename, frame)
                print(f"📷 手动截图: {filename}")
        
        elif key == ord('r'):
            # 重置统计
            logger.info("[System] 重置统计")
            metrics.detection_stats = {
                'total_frames': 0,
                'conflict_detected': 0,
                'alerts_sent': 0
            }
    
    def stop(self):
        """停止系统"""
        logger.info("[System] 正在停止系统...")
        
        self.running = False
        
        # 停止采集
        try:
            self.audio_capture.stop()
            self.video_capture.stop()
        except Exception as e:
            logger.error(f"[System] 停止采集失败: {e}")
        
        # 关闭UI
        self.ui_renderer.close()
        
        # 打印统计
        self._print_summary()
        
        logger.info("[System] 系统已停止")
    
    def _print_summary(self):
        """打印运行摘要"""
        print("\n" + "=" * 60)
        print("  运行摘要")
        print("=" * 60)
        
        # 性能摘要
        perf_summary = metrics.get_summary()
        print(f"性能指标:")
        print(f"  - 平均FPS: {perf_summary['avg_fps']:.1f}")
        print(f"  - 总处理帧数: {perf_summary['detection_stats']['total_frames']}")
        
        # 延迟统计
        if perf_summary['latencies']:
            print(f"\n延迟统计 (ms):")
            for module, stats in perf_summary['latencies'].items():
                print(f"  - {module}: avg={stats['avg']:.1f}, max={stats['max']:.1f}")
        
        # 预警摘要
        alert_summary = self.alert_manager.get_summary()
        print(f"\n预警统计:")
        print(f"  - 总预警次数: {alert_summary['total_alerts']}")
        print(f"  - 高风险: {alert_summary['high_risk']}")
        print(f"  - 中风险: {alert_summary['medium_risk']}")
        print(f"  - 低风险: {alert_summary['low_risk']}")
        
        print("=" * 60 + "\n")


def check_dependencies():
    """检查依赖"""
    required = ['cv2', 'numpy', 'pyaudio']
    missing = []
    
    for pkg in required:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    
    if missing:
        print(f"缺少依赖: {', '.join(missing)}")
        print("请安装: pip install opencv-python numpy pyaudio")
        return False
    
    return True


def main():
    """主入口"""
    # 检查依赖
    if not check_dependencies():
        return 1
    
    # 创建系统实例
    system = ConflictDetectionSystem()
    
    # 启动
    try:
        system.start()
    except Exception as e:
        logger.error(f"[Main] 系统异常: {e}", exc_info=True)
        return 1
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
