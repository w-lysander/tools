"""
计时器模块 - 实现番茄工作法计时器和休息提醒功能

提供学习计时、休息提醒、自定义设置等功能
"""

import threading
import time
import platform
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
from enum import Enum

from data_manager import data_manager


class TimerState(Enum):
    """计时器状态枚举"""
    STOPPED = "stopped"
    WORK_RUNNING = "work_running"
    BREAK_RUNNING = "break_running"
    LONG_BREAK_RUNNING = "long_break_running"
    PAUSED = "paused"


@dataclass
class TimerSettings:
    """计时器设置数据类"""
    work_duration: int  # 工作时长（分钟）
    break_duration: int  # 休息时长（分钟）
    long_break_duration: int  # 长休息时长（分钟）
    sessions_until_long_break: int  # 多少个工作周期后长休息
    auto_start_breaks: bool  # 自动开始休息
    auto_start_works: bool  # 自动开始工作


@dataclass
class TimerSession:
    """计时器会话数据类"""
    session_number: int  # 会话编号
    work_start_time: Optional[datetime]
    work_end_time: Optional[datetime]
    break_start_time: Optional[datetime]
    break_end_time: Optional[datetime]
    is_long_break: bool  # 是否为长休息
    completed: bool  # 是否完成


class PomodoroTimer:
    """
    番茄工作法计时器 - 管理工作和休息周期
    """

    def __init__(self, user_id: int):
        """
        初始化番茄计时器

        Args:
            user_id: 用户ID
        """
        self.user_id = user_id
        self.state = TimerState.STOPPED
        self.settings = self._load_settings()
        self.current_session: Optional[TimerSession] = None
        self.session_count = 0
        self.remaining_seconds = 0
        self.timer_thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()
        self.listeners: List[Callable] = []

        # 音频提醒相关
        self.notification_enabled = True

    def add_listener(self, callback: Callable):
        """
        添加事件监听器

        Args:
            callback: 回调函数，参数为(event_type, data)
        """
        self.listeners.append(callback)

    def _notify_listeners(self, event_type: str, data: Any = None):
        """通知所有监听器"""
        for listener in self.listeners:
            try:
                listener(event_type, data)
            except Exception as e:
                print(f"计时器监听器回调错误: {e}")

    def _load_settings(self) -> TimerSettings:
        """加载计时器设置"""
        settings_data = data_manager.get_timer_settings(self.user_id)

        return TimerSettings(
            work_duration=settings_data['work_duration'],
            break_duration=settings_data['break_duration'],
            long_break_duration=settings_data['long_break_duration'],
            sessions_until_long_break=settings_data['sessions_until_long_break'],
            auto_start_breaks=settings_data['auto_start_breaks'],
            auto_start_works=settings_data['auto_start_works']
        )

    def update_settings(self, settings: Dict[str, Any]):
        """
        更新计时器设置

        Args:
            settings: 设置字典
        """
        # 更新内存中的设置
        for key, value in settings.items():
            if hasattr(self.settings, key):
                setattr(self.settings, key, value)

        # 保存到数据库
        data_manager.save_timer_settings(self.user_id, {
            'work_duration': self.settings.work_duration,
            'break_duration': self.settings.break_duration,
            'long_break_duration': self.settings.long_break_duration,
            'sessions_until_long_break': self.settings.sessions_until_long_break,
            'auto_start_breaks': self.settings.auto_start_breaks,
            'auto_start_works': self.settings.auto_start_works
        })

        self._notify_listeners("settings_updated", settings)

    def start_work_session(self):
        """
        开始工作会话

        Raises:
            RuntimeError: 如果计时器已在运行
        """
        if self.state != TimerState.STOPPED and self.state != TimerState.BREAK_RUNNING:
            raise RuntimeError(f"计时器正在运行中，当前状态: {self.state.value}")

        self.session_count += 1
        is_long_break_time = (self.session_count % self.settings.sessions_until_long_break == 0)

        self.current_session = TimerSession(
            session_number=self.session_count,
            work_start_time=datetime.now(),
            work_end_time=None,
            break_start_time=None,
            break_end_time=None,
            is_long_break=is_long_break_time,
            completed=False
        )

        self.state = TimerState.WORK_RUNNING
        self.remaining_seconds = self.settings.work_duration * 60

        self._notify_listeners("work_started", {
            "session_number": self.session_count,
            "duration_minutes": self.settings.work_duration
        })

        # 启动计时器线程
        self._start_timer_thread()

    def start_break_session(self, auto_start: bool = False):
        """
        开始休息会话

        Args:
            auto_start: 是否为自动开始

        Raises:
            RuntimeError: 如果没有活跃的工作会话或已在休息
        """
        if not self.current_session or self.state not in [TimerState.WORK_RUNNING, TimerState.STOPPED]:
            raise RuntimeError("没有可休息的工作会话")

        if self.state in [TimerState.BREAK_RUNNING, TimerState.LONG_BREAK_RUNNING]:
            raise RuntimeError("已经在休息中")

        # 完成工作会话
        self.current_session.work_end_time = datetime.now()
        self.current_session.completed = True

        # 开始休息
        break_duration = (self.settings.long_break_duration
                         if self.current_session.is_long_break
                         else self.settings.break_duration)

        self.current_session.break_start_time = datetime.now()
        self.state = (TimerState.LONG_BREAK_RUNNING
                     if self.current_session.is_long_break
                     else TimerState.BREAK_RUNNING)
        self.remaining_seconds = break_duration * 60

        self._notify_listeners("break_started", {
            "session_number": self.session_count,
            "break_duration": break_duration,
            "is_long_break": self.current_session.is_long_break,
            "auto_start": auto_start
        })

        # 启动计时器线程
        self._start_timer_thread()

    def pause_timer(self):
        """暂停计时器"""
        if self.state in [TimerState.WORK_RUNNING, TimerState.BREAK_RUNNING, TimerState.LONG_BREAK_RUNNING]:
            self.state = TimerState.PAUSED
            self._notify_listeners("timer_paused", {
                "remaining_seconds": self.remaining_seconds
            })

    def resume_timer(self):
        """恢复计时器"""
        if self.state == TimerState.PAUSED:
            original_state = self.state
            # 恢复到之前的运行状态
            if self.current_session and self.current_session.break_start_time:
                self.state = (TimerState.LONG_BREAK_RUNNING
                             if self.current_session.is_long_break
                             else TimerState.BREAK_RUNNING)
            else:
                self.state = TimerState.WORK_RUNNING

            self._notify_listeners("timer_resumed", {
                "remaining_seconds": self.remaining_seconds
            })

            # 重新启动计时器线程
            self._start_timer_thread()

    def stop_timer(self):
        """停止计时器"""
        self.state = TimerState.STOPPED
        self.stop_event.set()

        if self.timer_thread and self.timer_thread.is_alive():
            self.timer_thread.join(timeout=1.0)

        self._notify_listeners("timer_stopped", {
            "session": self.current_session
        })

        self.current_session = None

    def skip_break(self):
        """跳过当前休息，直接开始下一个工作会话"""
        if self.state in [TimerState.BREAK_RUNNING, TimerState.LONG_BREAK_RUNNING]:
            self.current_session.break_end_time = datetime.now()
            self.stop_timer()

            # 如果启用了自动开始工作，立即开始下一个工作会话
            if self.settings.auto_start_works:
                self.start_work_session()

    def _start_timer_thread(self):
        """启动计时器线程"""
        self.stop_event.clear()
        self.timer_thread = threading.Thread(target=self._timer_loop, daemon=True)
        self.timer_thread.start()

    def _timer_loop(self):
        """计时器循环"""
        while not self.stop_event.is_set() and self.remaining_seconds > 0:
            if self.state != TimerState.PAUSED:
                time.sleep(1)
                self.remaining_seconds -= 1

                # 每分钟通知一次
                if self.remaining_seconds % 60 == 0:
                    self._notify_listeners("timer_tick", {
                        "remaining_seconds": self.remaining_seconds,
                        "remaining_minutes": self.remaining_seconds // 60
                    })
            else:
                time.sleep(0.1)  # 暂停时减少CPU使用

        if not self.stop_event.is_set():
            # 时间到，触发完成事件
            self._on_timer_complete()

    def _on_timer_complete(self):
        """计时器完成处理"""
        if self.state == TimerState.WORK_RUNNING:
            # 工作时间结束
            self.current_session.work_end_time = datetime.now()

            self._notify_listeners("work_completed", {
                "session": self.current_session
            })

            # 发送工作完成通知
            self._send_notification("工作时间结束！", "该休息一下了")

            # 自动开始休息
            if self.settings.auto_start_breaks:
                self.start_break_session(auto_start=True)
            else:
                self.state = TimerState.STOPPED

        elif self.state in [TimerState.BREAK_RUNNING, TimerState.LONG_BREAK_RUNNING]:
            # 休息时间结束
            self.current_session.break_end_time = datetime.now()

            self._notify_listeners("break_completed", {
                "session": self.current_session
            })

            # 发送休息完成通知
            break_type = "长休息" if self.current_session.is_long_break else "休息"
            self._send_notification(f"{break_type}时间结束！", "开始学习吧！")

            # 自动开始工作
            if self.settings.auto_start_works:
                self.start_work_session()
            else:
                self.state = TimerState.STOPPED

    def _send_notification(self, title: str, message: str):
        """发送系统通知"""
        if not self.notification_enabled:
            return

        try:
            system = platform.system()

            if system == "Windows":
                # Windows通知
                import ctypes
                ctypes.windll.user32.MessageBoxW(0, message, title, 0x40)  # MB_ICONINFORMATION

            elif system == "Darwin":  # macOS
                import subprocess
                subprocess.run([
                    "osascript", "-e",
                    f'display notification "{message}" with title "{title}"'
                ], capture_output=True)

            elif system == "Linux":
                # Linux通知（需要notify-send）
                import subprocess
                subprocess.run([
                    "notify-send", title, message
                ], capture_output=True)

            # 播放提示音（跨平台）
            print(f"\a{title}: {message}")  # 终端铃声

        except Exception as e:
            print(f"发送通知失败: {e}")

    def get_timer_info(self) -> Dict[str, Any]:
        """
        获取计时器当前信息

        Returns:
            计时器信息字典
        """
        return {
            "state": self.state.value,
            "remaining_seconds": self.remaining_seconds,
            "remaining_minutes": self.remaining_seconds // 60,
            "current_session": self.current_session.session_number if self.current_session else None,
            "session_count": self.session_count,
            "is_long_break_next": ((self.session_count + 1) % self.settings.sessions_until_long_break == 0),
            "settings": {
                "work_duration": self.settings.work_duration,
                "break_duration": self.settings.break_duration,
                "long_break_duration": self.settings.long_break_duration,
                "sessions_until_long_break": self.settings.sessions_until_long_break,
                "auto_start_breaks": self.settings.auto_start_breaks,
                "auto_start_works": self.settings.auto_start_works
            }
        }

    def get_session_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        获取会话历史（暂时使用内存数据，未来可扩展到数据库）

        Args:
            limit: 返回的会话数量限制

        Returns:
            会话历史列表
        """
        # TODO: 实现从数据库获取会话历史的逻辑
        return []

    def reset_session_count(self):
        """重置会话计数"""
        self.session_count = 0
        self._notify_listeners("session_count_reset")


# 全局计时器管理器
_timers = {}
_timer_lock = threading.Lock()


def get_pomodoro_timer(user_id: int) -> PomodoroTimer:
    """
    获取用户的番茄计时器实例

    Args:
        user_id: 用户ID

    Returns:
        PomodoroTimer实例
    """
    with _timer_lock:
        if user_id not in _timers:
            _timers[user_id] = PomodoroTimer(user_id)
        return _timers[user_id]


def format_time(seconds: int) -> str:
    """
    格式化时间显示

    Args:
        seconds: 秒数

    Returns:
        格式化的时间字符串 (MM:SS)
    """
    minutes = seconds // 60
    secs = seconds % 60
    return f"{minutes:02d}:{secs:02d}"


if __name__ == "__main__":
    # 测试代码
    try:
        # 创建测试用户
        user_id = data_manager.create_user("timer_test")

        # 获取计时器
        timer = get_pomodoro_timer(user_id)

        # 设置较短的时间用于测试
        timer.update_settings({
            "work_duration": 1,  # 1分钟工作
            "break_duration": 1,  # 1分钟休息
            "auto_start_breaks": True,
            "auto_start_works": False
        })

        print("开始工作会话（1分钟）...")

        # 开始工作会话
        timer.start_work_session()

        # 等待工作完成和休息开始
        time.sleep(65)  # 等待65秒（工作1分钟 + 休息自动开始 + 缓冲）

        print("测试完成，停止计时器")
        timer.stop_timer()

        # 获取计时器信息
        info = timer.get_timer_info()
        print(f"计时器最终状态: {info['state']}")
        print(f"总会话数: {info['session_count']}")

        print("计时器模块测试完成！")

    except Exception as e:
        print(f"测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
