"""
学习跟踪模块 - 管理学习会话、目标设置和进度跟踪

提供学习会话的开始、结束、目标管理等功能
"""

import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
from enum import Enum

from data_manager import data_manager
from gamification import gamification_engine


class SessionState(Enum):
    """学习会话状态枚举"""
    NOT_STARTED = "not_started"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


@dataclass
class StudySession:
    """学习会话数据类"""
    id: Optional[int]
    user_id: int
    subject: str
    start_time: Optional[datetime]
    end_time: Optional[datetime]
    duration_minutes: int
    notes: str
    xp_earned: int
    state: SessionState
    paused_time: int  # 暂停的总时长（秒）

    @property
    def actual_duration(self) -> int:
        """获取实际学习时长（分钟）"""
        if self.state == SessionState.ACTIVE and self.start_time:
            elapsed = int((datetime.now() - self.start_time).total_seconds() / 60)
            return elapsed - (self.paused_time // 60)
        elif self.state == SessionState.COMPLETED and self.start_time and self.end_time:
            elapsed = int((self.end_time - self.start_time).total_seconds() / 60)
            return elapsed - (self.paused_time // 60)
        return 0

    @property
    def is_active(self) -> bool:
        """检查会话是否活跃"""
        return self.state == SessionState.ACTIVE


@dataclass
class StudyGoal:
    """学习目标数据类"""
    id: Optional[int]
    user_id: int
    title: str
    description: str
    target_hours: float
    deadline: Optional[str]
    completed: bool
    created_at: datetime
    completed_at: Optional[datetime]

    @property
    def progress_percentage(self) -> float:
        """计算目标进度百分比"""
        # 这里需要从数据管理器获取实际的学习时间
        # 简化实现，实际应该计算相关科目的学习时间
        return 0.0  # 暂时返回0，实际实现需要连接数据管理器

    @property
    def days_remaining(self) -> Optional[int]:
        """计算距离截止日期剩余天数"""
        if not self.deadline:
            return None
        try:
            deadline_date = datetime.strptime(self.deadline, "%Y-%m-%d").date()
            today = datetime.now().date()
            return (deadline_date - today).days
        except ValueError:
            return None

    @property
    def is_overdue(self) -> bool:
        """检查是否过期"""
        days = self.days_remaining
        return days is not None and days < 0


class StudyTracker:
    """
    学习跟踪器 - 管理学习会话和目标
    """

    def __init__(self, user_id: int):
        """
        初始化学习跟踪器

        Args:
            user_id: 用户ID
        """
        self.user_id = user_id
        self.current_session: Optional[StudySession] = None
        self.session_timer: Optional[threading.Timer] = None
        self.pause_start_time: Optional[datetime] = None
        self.listeners: List[Callable] = []  # 事件监听器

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
                print(f"监听器回调错误: {e}")

    def start_session(self, subject: str, notes: str = "") -> StudySession:
        """
        开始新的学习会话

        Args:
            subject: 学习科目
            notes: 学习笔记

        Returns:
            StudySession对象

        Raises:
            RuntimeError: 如果已有活跃会话
        """
        if self.current_session and self.current_session.is_active:
            raise RuntimeError("已有活跃的学习会话，请先结束当前会话")

        self.current_session = StudySession(
            id=None,
            user_id=self.user_id,
            subject=subject,
            start_time=datetime.now(),
            end_time=None,
            duration_minutes=0,
            notes=notes,
            xp_earned=0,
            state=SessionState.ACTIVE,
            paused_time=0
        )

        self._notify_listeners("session_started", {
            "subject": subject,
            "start_time": self.current_session.start_time
        })

        return self.current_session

    def pause_session(self) -> bool:
        """
        暂停当前学习会话

        Returns:
            是否成功暂停
        """
        if not self.current_session or not self.current_session.is_active:
            return False

        self.current_session.state = SessionState.PAUSED
        self.pause_start_time = datetime.now()

        self._notify_listeners("session_paused", {
            "pause_time": self.pause_start_time
        })

        return True

    def resume_session(self) -> bool:
        """
        恢复暂停的学习会话

        Returns:
            是否成功恢复
        """
        if not self.current_session or self.current_session.state != SessionState.PAUSED:
            return False

        if self.pause_start_time:
            pause_duration = int((datetime.now() - self.pause_start_time).total_seconds())
            self.current_session.paused_time += pause_duration
            self.pause_start_time = None

        self.current_session.state = SessionState.ACTIVE

        self._notify_listeners("session_resumed", {
            "resume_time": datetime.now()
        })

        return True

    def end_session(self, additional_notes: str = "") -> Optional[StudySession]:
        """
        结束当前学习会话

        Args:
            additional_notes: 额外的学习笔记

        Returns:
            完成的StudySession对象或None
        """
        if not self.current_session:
            return None

        # 如果会话被暂停，先计算暂停时间
        if self.current_session.state == SessionState.PAUSED and self.pause_start_time:
            pause_duration = int((datetime.now() - self.pause_start_time).total_seconds())
            self.current_session.paused_time += pause_duration

        end_time = datetime.now()
        duration_minutes = self.current_session.actual_duration

        # 计算XP奖励
        xp_earned = gamification_engine.calculate_study_xp(
            duration_minutes, self.current_session.subject
        )

        # 更新会话信息
        self.current_session.end_time = end_time
        self.current_session.duration_minutes = duration_minutes
        self.current_session.xp_earned = xp_earned
        self.current_session.state = SessionState.COMPLETED

        # 合并笔记
        if additional_notes:
            if self.current_session.notes:
                self.current_session.notes += f"\n{additional_notes}"
            else:
                self.current_session.notes = additional_notes

        # 保存到数据库
        session_id = data_manager.save_study_session(
            self.current_session.user_id,
            self.current_session.start_time,
            self.current_session.end_time,
            self.current_session.subject,
            self.current_session.notes,
            self.current_session.xp_earned
        )
        self.current_session.id = session_id

        # 奖励XP
        leveled_up, new_level = gamification_engine.award_xp(xp_earned, "学习会话完成")

        # 通知监听器
        self._notify_listeners("session_completed", {
            "session": self.current_session,
            "xp_earned": xp_earned,
            "leveled_up": leveled_up,
            "new_level": new_level
        })

        completed_session = self.current_session
        self.current_session = None

        return completed_session

    def get_current_session_info(self) -> Optional[Dict[str, Any]]:
        """
        获取当前会话信息

        Returns:
            当前会话信息字典或None
        """
        if not self.current_session:
            return None

        return {
            "subject": self.current_session.subject,
            "start_time": self.current_session.start_time,
            "duration_minutes": self.current_session.actual_duration,
            "state": self.current_session.state.value,
            "notes": self.current_session.notes
        }

    def create_goal(self, title: str, description: str = "",
                   target_hours: float = 0, deadline: str = None) -> StudyGoal:
        """
        创建学习目标

        Args:
            title: 目标标题
            description: 目标描述
            target_hours: 目标学习时长（小时）
            deadline: 截止日期（YYYY-MM-DD格式）

        Returns:
            StudyGoal对象
        """
        goal_id = data_manager.create_study_goal(
            self.user_id, title, description, target_hours, deadline
        )

        goal = StudyGoal(
            id=goal_id,
            user_id=self.user_id,
            title=title,
            description=description,
            target_hours=target_hours,
            deadline=deadline,
            completed=False,
            created_at=datetime.now(),
            completed_at=None
        )

        self._notify_listeners("goal_created", {"goal": goal})

        return goal

    def get_goals(self, include_completed: bool = True) -> List[StudyGoal]:
        """
        获取用户学习目标

        Args:
            include_completed: 是否包含已完成的目标

        Returns:
            学习目标列表
        """
        goals_data = data_manager.get_study_goals(self.user_id, include_completed)

        goals = []
        for data in goals_data:
            goal = StudyGoal(
                id=data['id'],
                user_id=data['user_id'],
                title=data['title'],
                description=data['description'],
                target_hours=data['target_hours'],
                deadline=data['deadline'],
                completed=data['completed'],
                created_at=datetime.strptime(data['created_at'], "%Y-%m-%d %H:%M:%S"),
                completed_at=None  # 暂时不支持完成时间
            )
            goals.append(goal)

        return goals

    def update_goal_progress(self, goal_id: int, completed: bool = None):
        """
        更新学习目标进度

        Args:
            goal_id: 目标ID
            completed: 是否完成
        """
        data_manager.update_goal_progress(goal_id, completed)

        if completed:
            # 奖励完成目标的XP
            gamification_engine.award_goal_achievement("normal")

            self._notify_listeners("goal_completed", {"goal_id": goal_id})

    def get_study_stats(self, days: int = 7) -> Dict[str, Any]:
        """
        获取学习统计信息

        Args:
            days: 统计天数

        Returns:
            统计信息字典
        """
        stats = data_manager.get_learning_stats(self.user_id, days)

        # 添加额外统计
        goals = self.get_goals(include_completed=True)
        completed_goals = [g for g in goals if g.completed]
        active_goals = [g for g in goals if not g.completed]

        stats.update({
            'total_goals': len(goals),
            'completed_goals': len(completed_goals),
            'active_goals': len(active_goals),
            'goal_completion_rate': len(completed_goals) / len(goals) if goals else 0
        })

        return stats

    def get_subject_breakdown(self, days: int = 30) -> Dict[str, float]:
        """
        获取科目学习时间 breakdown

        Args:
            days: 统计天数

        Returns:
            科目时间字典
        """
        sessions = data_manager.get_study_sessions(self.user_id, days)

        subject_times = {}
        for session in sessions:
            subject = session['subject'] or '未分类'
            subject_times[subject] = subject_times.get(subject, 0) + session['duration_minutes']

        # 转换为小时
        return {subject: minutes / 60 for subject, minutes in subject_times.items()}

    def get_streak_info(self) -> Dict[str, Any]:
        """
        获取连续学习信息

        Args:
            user_id: 用户ID

        Returns:
            连续学习信息字典
        """
        user_data = data_manager.get_user(gamification_engine.player.username) if gamification_engine.player else None

        if not user_data:
            return {"current_streak": 0, "longest_streak": 0}

        return {
            "current_streak": user_data.get('current_streak', 0),
            "longest_streak": user_data.get('longest_streak', 0)
        }

    def generate_session_report(self, session: StudySession) -> str:
        """
        生成会话报告

        Args:
            session: 学习会话

        Returns:
            报告文本
        """
        report = f"""
学习会话报告
{'='*30}
科目: {session.subject}
开始时间: {session.start_time.strftime('%Y-%m-%d %H:%M:%S') if session.start_time else 'N/A'}
结束时间: {session.end_time.strftime('%Y-%m-%d %H:%M:%S') if session.end_time else 'N/A'}
学习时长: {session.duration_minutes} 分钟
获得经验: {session.xp_earned} XP
状态: {session.state.value}
"""

        if session.notes:
            report += f"\n学习笔记:\n{session.notes}\n"

        return report.strip()


# 全局学习跟踪器管理器
_study_trackers = {}
_tracker_lock = threading.Lock()


def get_study_tracker(user_id: int) -> StudyTracker:
    """
    获取用户的学习跟踪器实例

    Args:
        user_id: 用户ID

    Returns:
        StudyTracker实例
    """
    with _tracker_lock:
        if user_id not in _study_trackers:
            _study_trackers[user_id] = StudyTracker(user_id)
        return _study_trackers[user_id]


def cleanup_inactive_trackers():
    """清理非活跃的跟踪器（可选功能）"""
    with _tracker_lock:
        # 实现清理逻辑（暂时保留所有跟踪器）
        pass


if __name__ == "__main__":
    # 测试代码
    try:
        # 创建测试用户
        user_id = data_manager.create_user("tracker_test")

        # 加载游戏化引擎
        gamification_engine.load_player("tracker_test")

        # 获取学习跟踪器
        tracker = get_study_tracker(user_id)

        # 测试学习目标创建
        goal = tracker.create_goal(
            "完成Python学习应用",
            "开发一个完整的学习监督应用，包含游戏化元素",
            40.0,
            "2024-12-31"
        )
        print(f"创建学习目标: {goal.title}, ID: {goal.id}")

        # 开始学习会话
        session = tracker.start_session("Python编程", "开始实现学习跟踪模块")
        print(f"开始学习会话: {session.subject}")

        # 模拟学习一段时间
        time.sleep(2)  # 2秒钟

        # 暂停会话
        tracker.pause_session()
        print("会话已暂停")

        time.sleep(1)  # 暂停1秒

        # 恢复会话
        tracker.resume_session()
        print("会话已恢复")

        time.sleep(2)  # 再学习2秒

        # 结束会话
        completed_session = tracker.end_session("完成了基础框架实现")
        if completed_session:
            print(f"会话完成: {completed_session.duration_minutes}分钟, 获得{completed_session.xp_earned}XP")

        # 获取统计信息
        stats = tracker.get_study_stats()
        print(f"学习统计: 总时长{stats['total_hours']}小时, {stats['session_count']}个会话")

        # 生成报告
        report = tracker.generate_session_report(completed_session)
        print(f"\n会话报告:\n{report}")

        print("学习跟踪模块测试完成！")

    except Exception as e:
        print(f"测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
