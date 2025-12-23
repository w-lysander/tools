"""
数据管理模块 - 负责学习数据的持久化、汇总和导入导出功能

支持SQLite数据库存储和JSON格式导入导出
包含用户配置文件、学习会话记录、游戏化状态等数据管理
"""

import sqlite3
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import threading


class DataManager:
    """
    数据管理器类，负责所有数据的持久化和检索
    """

    def __init__(self, db_path: str = "study_tracker.db"):
        """
        初始化数据管理器

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path
        self.lock = threading.Lock()
        self._init_database()

    def _init_database(self):
        """初始化数据库表结构"""
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # 用户配置文件表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    total_xp INTEGER DEFAULT 0,
                    level INTEGER DEFAULT 1,
                    current_streak INTEGER DEFAULT 0,
                    longest_streak INTEGER DEFAULT 0
                )
            ''')

            # 学习会话表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS study_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    start_time TIMESTAMP,
                    end_time TIMESTAMP,
                    duration_minutes INTEGER,
                    subject TEXT,
                    notes TEXT,
                    xp_earned INTEGER DEFAULT 0,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')

            # 学习目标表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS study_goals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    title TEXT NOT NULL,
                    description TEXT,
                    target_hours REAL,
                    deadline DATE,
                    completed BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')

            # 怪物数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS monsters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    level INTEGER DEFAULT 1,
                    health INTEGER DEFAULT 100,
                    attack_power INTEGER DEFAULT 10,
                    xp_reward INTEGER DEFAULT 50,
                    defeated BOOLEAN DEFAULT FALSE,
                    defeated_at TIMESTAMP
                )
            ''')

            # 战斗记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS battles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    monster_id INTEGER,
                    user_level INTEGER,
                    monster_level INTEGER,
                    damage_dealt INTEGER,
                    xp_gained INTEGER,
                    victory BOOLEAN,
                    battle_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id),
                    FOREIGN KEY (monster_id) REFERENCES monsters (id)
                )
            ''')

            # 计时器设置表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS timer_settings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    work_duration INTEGER DEFAULT 25,  -- 工作时长（分钟）
                    break_duration INTEGER DEFAULT 5,   -- 休息时长（分钟）
                    long_break_duration INTEGER DEFAULT 15,  -- 长休息时长（分钟）
                    sessions_until_long_break INTEGER DEFAULT 4,
                    auto_start_breaks BOOLEAN DEFAULT TRUE,
                    auto_start_works BOOLEAN DEFAULT FALSE,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')

            conn.commit()
            conn.close()

    def create_user(self, username: str) -> int:
        """
        创建新用户

        Args:
            username: 用户名

        Returns:
            用户ID

        Raises:
            ValueError: 用户名已存在
        """
        with self.lock:
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()

                cursor.execute(
                    "INSERT INTO users (username) VALUES (?)",
                    (username,)
                )

                user_id = cursor.lastrowid
                conn.commit()
                conn.close()

                return user_id

            except sqlite3.IntegrityError:
                raise ValueError(f"用户名 '{username}' 已存在")

    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        """
        获取用户信息

        Args:
            username: 用户名

        Returns:
            用户信息字典或None
        """
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)
            )

            row = cursor.fetchone()
            conn.close()

            if row:
                return {
                    'id': row[0],
                    'username': row[1],
                    'created_at': row[2],
                    'total_xp': row[3],
                    'level': row[4],
                    'current_streak': row[5],
                    'longest_streak': row[6]
                }

            return None

    def update_user_stats(self, user_id: int, xp_gained: int = 0,
                         level: int = None, streak: int = None):
        """
        更新用户统计信息

        Args:
            user_id: 用户ID
            xp_gained: 获得的经验值
            level: 新等级
            streak: 新连续学习天数
        """
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # 获取当前数据
            cursor.execute("SELECT total_xp, level FROM users WHERE id = ?", (user_id,))
            current = cursor.fetchone()

            if current:
                new_xp = current[0] + xp_gained
                new_level = level if level is not None else current[1]

                cursor.execute("""
                    UPDATE users
                    SET total_xp = ?, level = ?,
                        current_streak = COALESCE(?, current_streak),
                        longest_streak = MAX(COALESCE(?, longest_streak), COALESCE(?, longest_streak))
                    WHERE id = ?
                """, (new_xp, new_level, streak, streak, streak, user_id))

            conn.commit()
            conn.close()

    def save_study_session(self, user_id: int, start_time: datetime,
                          end_time: datetime, subject: str = "",
                          notes: str = "", xp_earned: int = 0) -> int:
        """
        保存学习会话

        Args:
            user_id: 用户ID
            start_time: 开始时间
            end_time: 结束时间
            subject: 学习科目
            notes: 笔记
            xp_earned: 获得的经验值

        Returns:
            会话ID
        """
        duration_minutes = int((end_time - start_time).total_seconds() / 60)

        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO study_sessions
                (user_id, start_time, end_time, duration_minutes, subject, notes, xp_earned)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (user_id, start_time.isoformat(), end_time.isoformat(),
                  duration_minutes, subject, notes, xp_earned))

            session_id = cursor.lastrowid
            conn.commit()
            conn.close()

            return session_id

    def get_study_sessions(self, user_id: int, days: int = 30) -> List[Dict[str, Any]]:
        """
        获取用户的学习会话记录

        Args:
            user_id: 用户ID
            days: 过去多少天的记录

        Returns:
            学习会话列表
        """
        cutoff_date = datetime.now() - timedelta(days=days)

        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                SELECT id, start_time, end_time, duration_minutes, subject, notes, xp_earned
                FROM study_sessions
                WHERE user_id = ? AND start_time >= ?
                ORDER BY start_time DESC
            """, (user_id, cutoff_date.isoformat()))

            sessions = []
            for row in cursor.fetchall():
                sessions.append({
                    'id': row[0],
                    'start_time': datetime.fromisoformat(row[1]),
                    'end_time': datetime.fromisoformat(row[2]),
                    'duration_minutes': row[3],
                    'subject': row[4],
                    'notes': row[5],
                    'xp_earned': row[6]
                })

            conn.close()
            return sessions

    def create_study_goal(self, user_id: int, title: str, description: str = "",
                         target_hours: float = 0, deadline: str = None) -> int:
        """
        创建学习目标

        Args:
            user_id: 用户ID
            title: 目标标题
            description: 目标描述
            target_hours: 目标学习时长（小时）
            deadline: 截止日期（YYYY-MM-DD格式）

        Returns:
            目标ID
        """
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO study_goals
                (user_id, title, description, target_hours, deadline)
                VALUES (?, ?, ?, ?, ?)
            """, (user_id, title, description, target_hours, deadline))

            goal_id = cursor.lastrowid
            conn.commit()
            conn.close()

            return goal_id

    def get_study_goals(self, user_id: int, include_completed: bool = True) -> List[Dict[str, Any]]:
        """
        获取用户学习目标

        Args:
            user_id: 用户ID
            include_completed: 是否包含已完成的目标

        Returns:
            学习目标列表
        """
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            if include_completed:
                cursor.execute("""
                    SELECT id, title, description, target_hours, deadline, completed, created_at
                    FROM study_goals
                    WHERE user_id = ?
                    ORDER BY created_at DESC
                """, (user_id,))
            else:
                cursor.execute("""
                    SELECT id, title, description, target_hours, deadline, completed, created_at
                    FROM study_goals
                    WHERE user_id = ? AND completed = FALSE
                    ORDER BY created_at DESC
                """, (user_id,))

            goals = []
            for row in cursor.fetchall():
                goals.append({
                    'id': row[0],
                    'title': row[1],
                    'description': row[2],
                    'target_hours': row[3],
                    'deadline': row[4],
                    'completed': bool(row[5]),
                    'created_at': row[6]
                })

            conn.close()
            return goals

    def update_goal_progress(self, goal_id: int, completed: bool = None):
        """
        更新学习目标进度

        Args:
            goal_id: 目标ID
            completed: 是否完成
        """
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            if completed is not None:
                cursor.execute(
                    "UPDATE study_goals SET completed = ? WHERE id = ?",
                    (completed, goal_id)
                )

            conn.commit()
            conn.close()

    def get_learning_stats(self, user_id: int, days: int = 30) -> Dict[str, Any]:
        """
        获取学习统计数据

        Args:
            user_id: 用户ID
            days: 统计时间范围（天）

        Returns:
            统计数据字典
        """
        cutoff_date = datetime.now() - timedelta(days=days)

        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # 总学习时间
            cursor.execute("""
                SELECT SUM(duration_minutes) as total_minutes,
                       COUNT(*) as session_count,
                       AVG(duration_minutes) as avg_session,
                       MAX(duration_minutes) as longest_session
                FROM study_sessions
                WHERE user_id = ? AND start_time >= ?
            """, (user_id, cutoff_date.isoformat()))

            stats_row = cursor.fetchone()

            # 每日学习时间分布
            cursor.execute("""
                SELECT DATE(start_time) as date, SUM(duration_minutes) as daily_minutes
                FROM study_sessions
                WHERE user_id = ? AND start_time >= ?
                GROUP BY DATE(start_time)
                ORDER BY date
            """, (user_id, cutoff_date.isoformat()))

            daily_stats = cursor.fetchall()

            # 科目分布
            cursor.execute("""
                SELECT subject, SUM(duration_minutes) as total_minutes, COUNT(*) as sessions
                FROM study_sessions
                WHERE user_id = ? AND start_time >= ? AND subject != ''
                GROUP BY subject
                ORDER BY total_minutes DESC
            """, (user_id, cutoff_date.isoformat()))

            subject_stats = cursor.fetchall()

            conn.close()

            return {
                'total_minutes': stats_row[0] or 0,
                'total_hours': round((stats_row[0] or 0) / 60, 2),
                'session_count': stats_row[1] or 0,
                'avg_session_minutes': round(stats_row[2] or 0, 1),
                'longest_session_minutes': stats_row[3] or 0,
                'daily_stats': [{'date': row[0], 'minutes': row[1]} for row in daily_stats],
                'subject_stats': [{'subject': row[0], 'minutes': row[1], 'sessions': row[2]}
                                for row in subject_stats]
            }

    def get_timer_settings(self, user_id: int) -> Dict[str, Any]:
        """
        获取计时器设置

        Args:
            user_id: 用户ID

        Returns:
            计时器设置字典
        """
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute("SELECT * FROM timer_settings WHERE user_id = ?", (user_id,))
            row = cursor.fetchone()

            if row:
                settings = {
                    'id': row[0],
                    'user_id': row[1],
                    'work_duration': row[2],
                    'break_duration': row[3],
                    'long_break_duration': row[4],
                    'sessions_until_long_break': row[5],
                    'auto_start_breaks': bool(row[6]),
                    'auto_start_works': bool(row[7])
                }
            else:
                # 默认设置
                settings = {
                    'work_duration': 25,
                    'break_duration': 5,
                    'long_break_duration': 15,
                    'sessions_until_long_break': 4,
                    'auto_start_breaks': True,
                    'auto_start_works': False
                }

            conn.close()
            return settings

    def save_timer_settings(self, user_id: int, settings: Dict[str, Any]):
        """
        保存计时器设置

        Args:
            user_id: 用户ID
            settings: 计时器设置字典
        """
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # 检查是否已存在设置
            cursor.execute("SELECT id FROM timer_settings WHERE user_id = ?", (user_id,))
            existing = cursor.fetchone()

            if existing:
                cursor.execute("""
                    UPDATE timer_settings SET
                        work_duration = ?,
                        break_duration = ?,
                        long_break_duration = ?,
                        sessions_until_long_break = ?,
                        auto_start_breaks = ?,
                        auto_start_works = ?
                    WHERE user_id = ?
                """, (
                    settings['work_duration'],
                    settings['break_duration'],
                    settings['long_break_duration'],
                    settings['sessions_until_long_break'],
                    settings['auto_start_breaks'],
                    settings['auto_start_works'],
                    user_id
                ))
            else:
                cursor.execute("""
                    INSERT INTO timer_settings
                    (user_id, work_duration, break_duration, long_break_duration,
                     sessions_until_long_break, auto_start_breaks, auto_start_works)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    user_id,
                    settings['work_duration'],
                    settings['break_duration'],
                    settings['long_break_duration'],
                    settings['sessions_until_long_break'],
                    settings['auto_start_breaks'],
                    settings['auto_start_works']
                ))

            conn.commit()
            conn.close()

    def export_data(self, user_id: int, export_path: str):
        """
        导出用户数据到JSON文件

        Args:
            user_id: 用户ID
            export_path: 导出文件路径
        """
        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # 获取用户基本信息
            cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            user_row = cursor.fetchone()

            if not user_row:
                raise ValueError("用户不存在")

            # 获取所有相关数据
            data = {
                'export_time': datetime.now().isoformat(),
                'user': {
                    'id': user_row[0],
                    'username': user_row[1],
                    'created_at': user_row[2],
                    'total_xp': user_row[3],
                    'level': user_row[4],
                    'current_streak': user_row[5],
                    'longest_streak': user_row[6]
                },
                'study_sessions': [],
                'study_goals': [],
                'timer_settings': {}
            }

            # 学习会话
            cursor.execute("SELECT * FROM study_sessions WHERE user_id = ?", (user_id,))
            for row in cursor.fetchall():
                data['study_sessions'].append({
                    'id': row[0],
                    'user_id': row[1],
                    'start_time': row[2],
                    'end_time': row[3],
                    'duration_minutes': row[4],
                    'subject': row[5],
                    'notes': row[6],
                    'xp_earned': row[7]
                })

            # 学习目标
            cursor.execute("SELECT * FROM study_goals WHERE user_id = ?", (user_id,))
            for row in cursor.fetchall():
                data['study_goals'].append({
                    'id': row[0],
                    'user_id': row[1],
                    'title': row[2],
                    'description': row[3],
                    'target_hours': row[4],
                    'deadline': row[5],
                    'completed': bool(row[6]),
                    'created_at': row[7]
                })

            # 计时器设置
            cursor.execute("SELECT * FROM timer_settings WHERE user_id = ?", (user_id,))
            timer_row = cursor.fetchone()
            if timer_row:
                data['timer_settings'] = {
                    'work_duration': timer_row[2],
                    'break_duration': timer_row[3],
                    'long_break_duration': timer_row[4],
                    'sessions_until_long_break': timer_row[5],
                    'auto_start_breaks': bool(timer_row[6]),
                    'auto_start_works': bool(timer_row[7])
                }

            conn.close()

            # 保存到JSON文件
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

    def import_data(self, import_path: str) -> int:
        """
        从JSON文件导入用户数据

        Args:
            import_path: 导入文件路径

        Returns:
            导入的用户ID
        """
        with open(import_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        with self.lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # 导入用户信息
            user_data = data['user']
            try:
                cursor.execute("""
                    INSERT INTO users (username, created_at, total_xp, level, current_streak, longest_streak)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    user_data['username'],
                    user_data['created_at'],
                    user_data['total_xp'],
                    user_data['level'],
                    user_data['current_streak'],
                    user_data['longest_streak']
                ))
                user_id = cursor.lastrowid
            except sqlite3.IntegrityError:
                # 如果用户名已存在，使用现有用户ID
                cursor.execute("SELECT id FROM users WHERE username = ?", (user_data['username'],))
                user_id = cursor.fetchone()[0]

            # 导入学习会话
            for session in data['study_sessions']:
                cursor.execute("""
                    INSERT INTO study_sessions
                    (user_id, start_time, end_time, duration_minutes, subject, notes, xp_earned)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    user_id,
                    session['start_time'],
                    session['end_time'],
                    session['duration_minutes'],
                    session['subject'],
                    session['notes'],
                    session['xp_earned']
                ))

            # 导入学习目标
            for goal in data['study_goals']:
                cursor.execute("""
                    INSERT INTO study_goals
                    (user_id, title, description, target_hours, deadline, completed, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    user_id,
                    goal['title'],
                    goal['description'],
                    goal['target_hours'],
                    goal['deadline'],
                    goal['completed'],
                    goal['created_at']
                ))

            # 导入计时器设置
            if data['timer_settings']:
                settings = data['timer_settings']
                cursor.execute("""
                    INSERT INTO timer_settings
                    (user_id, work_duration, break_duration, long_break_duration,
                     sessions_until_long_break, auto_start_breaks, auto_start_works)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    user_id,
                    settings['work_duration'],
                    settings['break_duration'],
                    settings['long_break_duration'],
                    settings['sessions_until_long_break'],
                    settings['auto_start_breaks'],
                    settings['auto_start_works']
                ))

            conn.commit()
            conn.close()

            return user_id


# 全局数据管理器实例
data_manager = DataManager()


if __name__ == "__main__":
    # 测试代码
    try:
        # 创建测试用户
        user_id = data_manager.create_user("test_user")
        print(f"创建用户成功，用户ID: {user_id}")

        # 更新用户统计
        data_manager.update_user_stats(user_id, xp_gained=100, level=2)

        # 创建学习目标
        goal_id = data_manager.create_study_goal(
            user_id, "完成Python项目", "开发一个完整的学习跟踪应用", 40.0, "2024-12-31"
        )
        print(f"创建学习目标成功，目标ID: {goal_id}")

        # 模拟学习会话
        start_time = datetime.now() - timedelta(minutes=30)
        end_time = datetime.now()
        session_id = data_manager.save_study_session(
            user_id, start_time, end_time, "Python编程", "完成了数据管理模块", 50
        )
        print(f"保存学习会话成功，会话ID: {session_id}")

        # 获取统计数据
        stats = data_manager.get_learning_stats(user_id, days=7)
        print(f"学习统计: 总时长 {stats['total_hours']} 小时，{stats['session_count']} 个会话")

        # 导出数据
        data_manager.export_data(user_id, "test_export.json")
        print("数据导出成功")

        # 导入数据测试
        new_user_id = data_manager.import_data("test_export.json")
        print(f"数据导入成功，新用户ID: {new_user_id}")

        print("数据管理模块测试完成！")

    except Exception as e:
        print(f"测试过程中出现错误: {e}")
