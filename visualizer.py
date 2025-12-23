"""
数据可视化模块 - 使用Matplotlib创建学习数据的图表和图形

提供学习进度、习惯分析、成就展示等多种可视化功能
"""

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Circle
from matplotlib import cm
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from collections import defaultdict
import os

from data_manager import data_manager
from gamification import gamification_engine


class StudyVisualizer:
    """
    学习数据可视化器 - 创建各种学习数据的图表
    """

    def __init__(self, save_path: str = "charts"):
        """
        初始化可视化器

        Args:
            save_path: 图表保存路径
        """
        self.save_path = save_path
        self.style_config = {
            'figure.figsize': (10, 6),
            'axes.grid': True,
            'grid.alpha': 0.3,
            'axes.labelsize': 12,
            'axes.titlesize': 14,
            'xtick.labelsize': 10,
            'ytick.labelsize': 10,
            'legend.fontsize': 10
        }

        # 确保保存目录存在
        os.makedirs(save_path, exist_ok=True)

        # 设置matplotlib样式
        plt.style.use('default')
        plt.rcParams.update(self.style_config)

    def create_daily_study_chart(self, user_id: int, days: int = 30,
                               save_file: str = None) -> str:
        """
        创建每日学习时间图表

        Args:
            user_id: 用户ID
            days: 显示天数
            save_file: 保存文件名

        Returns:
            图表文件路径
        """
        # 获取学习统计数据
        stats = data_manager.get_learning_stats(user_id, days)

        if not stats['daily_stats']:
            return self._create_empty_chart("每日学习时间", save_file or "daily_study.png")

        # 准备数据
        dates = []
        minutes = []

        for stat in stats['daily_stats']:
            dates.append(datetime.strptime(stat['date'], '%Y-%m-%d').date())
            minutes.append(stat['minutes'])

        # 如果没有足够数据，填充空数据
        if len(dates) < days:
            start_date = datetime.now().date() - timedelta(days=days-1)
            all_dates = [start_date + timedelta(days=i) for i in range(days)]
            date_to_minutes = dict(zip(dates, minutes))

            dates = all_dates
            minutes = [date_to_minutes.get(date, 0) for date in all_dates]

        # 创建图表
        fig, ax = plt.subplots(figsize=(12, 6))

        # 绘制柱状图
        bars = ax.bar(dates, minutes, color='#4CAF50', alpha=0.7, width=0.8)

        # 添加数值标签
        for bar, minute in zip(bars, minutes):
            if minute > 0:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height + 1,
                       f'{minute}min', ha='center', va='bottom', fontsize=9)

        # 设置标题和标签
        ax.set_title(f'最近{days}天每日学习时间', fontsize=16, fontweight='bold')
        ax.set_xlabel('日期')
        ax.set_ylabel('学习时间（分钟）')

        # 设置x轴日期格式
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, days//10)))

        # 旋转x轴标签
        plt.xticks(rotation=45)

        # 添加网格
        ax.grid(True, alpha=0.3)

        # 添加统计信息
        total_hours = stats['total_hours']
        avg_minutes = stats['avg_session_minutes']

        stats_text = f'总时长: {total_hours:.1f}小时\n平均会话: {avg_minutes:.1f}分钟\n会话数: {stats["session_count"]}'
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
               verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

        plt.tight_layout()

        # 保存图表
        filename = save_file or f"daily_study_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = os.path.join(self.save_path, filename)
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()

        return filepath

    def create_subject_breakdown_chart(self, user_id: int, days: int = 30,
                                     save_file: str = None) -> str:
        """
        创建科目学习时间分布饼图

        Args:
            user_id: 用户ID
            days: 统计天数
            save_file: 保存文件名

        Returns:
            图表文件路径
        """
        # 获取学习统计数据
        stats = data_manager.get_learning_stats(user_id, days)

        if not stats['subject_stats']:
            return self._create_empty_chart("科目学习分布", save_file or "subject_breakdown.png")

        # 准备数据
        subjects = []
        minutes = []

        for stat in stats['subject_stats']:
            subjects.append(stat['subject'] or '未分类')
            minutes.append(stat['minutes'])

        # 创建颜色映射
        colors = plt.cm.Set3(np.linspace(0, 1, len(subjects)))

        # 创建图表
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

        # 饼图
        wedges, texts, autotexts = ax1.pie(minutes, labels=subjects, autopct='%1.1f%%',
                                         colors=colors, startangle=90)
        ax1.set_title(f'最近{days}天科目学习分布', fontsize=14, fontweight='bold')

        # 调整饼图标签
        for text in texts:
            text.set_fontsize(10)
        for autotext in autotexts:
            autotext.set_fontsize(9)

        # 柱状图
        bars = ax2.barh(subjects, minutes, color=colors, alpha=0.7)
        ax2.set_title('学习时间对比', fontsize=14, fontweight='bold')
        ax2.set_xlabel('学习时间（分钟）')

        # 添加数值标签
        for bar, minute in zip(bars, minutes):
            width = bar.get_width()
            ax2.text(width + 1, bar.get_y() + bar.get_height()/2,
                    f'{minute}min', ha='left', va='center', fontsize=9)

        plt.tight_layout()

        # 保存图表
        filename = save_file or f"subject_breakdown_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = os.path.join(self.save_path, filename)
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()

        return filepath

    def create_xp_progress_chart(self, user_id: int, days: int = 30,
                               save_file: str = None) -> str:
        """
        创建XP积累趋势图表

        Args:
            user_id: 用户ID
            days: 显示天数
            save_file: 保存文件名

        Returns:
            图表文件路径
        """
        # 获取学习会话数据
        sessions = data_manager.get_study_sessions(user_id, days)

        if not sessions:
            return self._create_empty_chart("XP积累趋势", save_file or "xp_progress.png")

        # 计算累积XP
        dates = []
        xp_cumulative = []
        current_xp = 0

        # 按日期分组
        daily_xp = defaultdict(int)
        for session in sessions:
            date = session['start_time'].date()
            daily_xp[date] += session['xp_earned']

        # 生成连续日期
        start_date = datetime.now().date() - timedelta(days=days-1)
        all_dates = [start_date + timedelta(days=i) for i in range(days)]

        for date in all_dates:
            dates.append(date)
            current_xp += daily_xp.get(date, 0)
            xp_cumulative.append(current_xp)

        # 创建图表
        fig, ax = plt.subplots(figsize=(12, 6))

        # 绘制XP积累曲线
        ax.plot(dates, xp_cumulative, 'b-', linewidth=2, marker='o', markersize=4)

        # 填充区域
        ax.fill_between(dates, xp_cumulative, alpha=0.3, color='blue')

        # 设置标题和标签
        ax.set_title(f'最近{days}天XP积累趋势', fontsize=16, fontweight='bold')
        ax.set_xlabel('日期')
        ax.set_ylabel('累积经验值（XP）')

        # 设置x轴日期格式
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, days//10)))

        # 旋转x轴标签
        plt.xticks(rotation=45)

        # 添加网格
        ax.grid(True, alpha=0.3)

        # 添加当前XP信息（暂时跳过，需要先获取用户名）
        # TODO: 修复用户信息获取
        pass

        plt.tight_layout()

        # 保存图表
        filename = save_file or f"xp_progress_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = os.path.join(self.save_path, filename)
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()

        return filepath

    def create_study_streak_chart(self, user_id: int, days: int = 90,
                                save_file: str = None) -> str:
        """
        创建学习连续性热力图

        Args:
            user_id: 用户ID
            days: 显示天数
            save_file: 保存文件名

        Returns:
            图表文件路径
        """
        # 获取学习会话数据
        sessions = data_manager.get_study_sessions(user_id, days)

        # 按日期统计学习分钟数
        study_days = set()
        for session in sessions:
            study_days.add(session['start_time'].date())

        # 创建日期矩阵
        start_date = datetime.now().date() - timedelta(days=days-1)
        date_matrix = []

        for week in range((days + 6) // 7):  # 计算需要多少周
            week_data = []
            for day in range(7):
                current_date = start_date + timedelta(days=week*7 + day)
                if current_date <= datetime.now().date():
                    minutes = sum(s['duration_minutes'] for s in sessions
                                if s['start_time'].date() == current_date)
                    week_data.append(minutes)
                else:
                    week_data.append(0)  # 未来的日期
            date_matrix.append(week_data)

        # 创建图表
        fig, ax = plt.subplots(figsize=(10, 8))

        # 创建热力图
        data = np.array(date_matrix)

        # 自定义颜色映射：无学习=白色，少量学习=浅色，大量学习=深色
        cmap = plt.cm.YlGnBu
        cmap.set_under('white')  # 0分钟显示为白色

        im = ax.imshow(data, cmap=cmap, aspect='equal', vmin=0.1, vmax=data.max() or 60)

        # 添加颜色条
        cbar = plt.colorbar(im, ax=ax, shrink=0.8)
        cbar.set_label('学习时间（分钟）')

        # 设置标签
        ax.set_title(f'学习习惯热力图（最近{days}天）', fontsize=16, fontweight='bold')

        # 设置x轴（星期）
        weekdays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
        ax.set_xticks(range(7))
        ax.set_xticklabels(weekdays)

        # 设置y轴（周数）
        weeks = len(date_matrix)
        ax.set_yticks(range(weeks))
        week_labels = [f'第{i+1}周' for i in range(weeks)]
        ax.set_yticklabels(week_labels)

        # 添加网格线
        ax.set_xticks(np.arange(-0.5, 7, 1), minor=True)
        ax.set_yticks(np.arange(-0.5, weeks, 1), minor=True)
        ax.grid(which='minor', color='black', linestyle='-', linewidth=1, alpha=0.3)

        # 在每个单元格中添加数值
        for i in range(weeks):
            for j in range(7):
                value = data[i, j]
                if value > 0:
                    ax.text(j, i, f'{int(value)}', ha='center', va='center',
                           color='black' if value < 30 else 'white', fontsize=8)

        plt.tight_layout()

        # 保存图表
        filename = save_file or f"study_streak_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = os.path.join(self.save_path, filename)
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()

        return filepath

    def create_level_progress_chart(self, user_id: int, save_file: str = None) -> str:
        """
        创建等级进度环形图

        Args:
            user_id: 用户ID
            save_file: 保存文件名

        Returns:
            图表文件路径
        """
        # 获取玩家数据（暂时使用默认值，需要先获取用户名）
        # TODO: 修复用户信息获取
        user_data = {
            'level': gamification_engine.player.level if gamification_engine.player else 1,
            'total_xp': gamification_engine.player.total_xp if gamification_engine.player else 0
        }

        level = user_data['level']
        total_xp = user_data['total_xp']

        # 计算当前等级进度
        xp_for_current_level = sum(100 + (i-1)*50 for i in range(1, level))
        xp_for_next_level = xp_for_current_level + 100 + (level-1)*50
        current_level_xp = total_xp - xp_for_current_level
        required_xp = xp_for_next_level - xp_for_current_level
        progress = current_level_xp / required_xp if required_xp > 0 else 1.0

        # 创建图表
        fig, ax = plt.subplots(figsize=(8, 8))

        # 创建环形进度条
        theta = np.linspace(0, 2*np.pi, 100)
        r = 1

        # 背景圆环
        ax.plot(r * np.cos(theta), r * np.sin(theta), 'lightgray', linewidth=20, alpha=0.3)

        # 进度圆环
        progress_theta = np.linspace(0, 2*np.pi * progress, 100)
        ax.plot(r * np.cos(progress_theta), r * np.sin(progress_theta),
               '#4CAF50', linewidth=20, alpha=0.8)

        # 设置坐标轴
        ax.set_xlim(-1.5, 1.5)
        ax.set_ylim(-1.5, 1.5)
        ax.set_aspect('equal')
        ax.axis('off')

        # 添加文字信息
        level_text = f'等级 {level}'
        progress_text = f'{current_level_xp}/{required_xp} XP'
        percent_text = f'{progress*100:.1f}%'

        ax.text(0, 0.3, level_text, ha='center', va='center', fontsize=24, fontweight='bold')
        ax.text(0, 0, progress_text, ha='center', va='center', fontsize=16)
        ax.text(0, -0.3, percent_text, ha='center', va='center', fontsize=18, color='#4CAF50', fontweight='bold')

        # 添加标题
        ax.set_title('等级进度', fontsize=16, fontweight='bold', y=1.1)

        plt.tight_layout()

        # 保存图表
        filename = save_file or f"level_progress_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = os.path.join(self.save_path, filename)
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()

        return filepath

    def create_comprehensive_report(self, user_id: int, save_path: str = None) -> List[str]:
        """
        创建综合学习报告（包含多个图表）

        Args:
            user_id: 用户ID
            save_path: 保存路径前缀

        Returns:
            生成的图表文件路径列表
        """
        charts = []

        # 创建各个图表
        try:
            prefix = save_path or f"report_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

            charts.append(self.create_daily_study_chart(user_id, save_file=f"{prefix}_daily.png"))
            charts.append(self.create_subject_breakdown_chart(user_id, save_file=f"{prefix}_subjects.png"))
            charts.append(self.create_xp_progress_chart(user_id, save_file=f"{prefix}_xp.png"))
            charts.append(self.create_study_streak_chart(user_id, save_file=f"{prefix}_streak.png"))
            charts.append(self.create_level_progress_chart(user_id, save_file=f"{prefix}_level.png"))

        except Exception as e:
            print(f"创建综合报告时出错: {e}")

        return charts

    def _create_empty_chart(self, title: str, filename: str) -> str:
        """
        创建空数据图表

        Args:
            title: 图表标题
            filename: 文件名

        Returns:
            图表文件路径
        """
        fig, ax = plt.subplots(figsize=(10, 6))

        ax.text(0.5, 0.5, '暂无数据', ha='center', va='center',
               transform=ax.transAxes, fontsize=16, color='gray')

        ax.set_title(title, fontsize=16, fontweight='bold')
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis('off')

        filepath = os.path.join(self.save_path, filename)
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()

        return filepath


# 全局可视化器实例
study_visualizer = StudyVisualizer()


def create_all_charts(user_id: int, output_dir: str = "charts") -> Dict[str, str]:
    """
    为用户创建所有类型的图表

    Args:
        user_id: 用户ID
        output_dir: 输出目录

    Returns:
        图表类型到文件路径的映射字典
    """
    visualizer = StudyVisualizer(output_dir)

    charts = {}

    try:
        charts['daily_study'] = visualizer.create_daily_study_chart(user_id)
        charts['subject_breakdown'] = visualizer.create_subject_breakdown_chart(user_id)
        charts['xp_progress'] = visualizer.create_xp_progress_chart(user_id)
        charts['study_streak'] = visualizer.create_study_streak_chart(user_id)
        charts['level_progress'] = visualizer.create_level_progress_chart(user_id)

        print(f"成功创建了 {len(charts)} 个图表")

    except Exception as e:
        print(f"创建图表时出错: {e}")

    return charts


if __name__ == "__main__":
    # 测试代码
    try:
        # 创建测试用户
        user_id = data_manager.create_user("viz_test")

        # 加载游戏化引擎
        gamification_engine.load_player("viz_test")

        # 创建一些测试数据
        from study_tracker import get_study_tracker
        tracker = get_study_tracker(user_id)

        # 模拟几天的学习数据
        subjects = ["Python编程", "数学", "英语", "物理"]
        import random

        for i in range(10):
            subject = random.choice(subjects)
            session = tracker.start_session(subject)

            # 模拟学习时间
            import time
            time.sleep(0.1)  # 短暂延迟

            tracker.end_session(f"完成了{subject}的学习")

        print("正在创建可视化图表...")

        # 创建图表
        charts = create_all_charts(user_id, "test_charts")

        print("创建的图表:")
        for chart_type, filepath in charts.items():
            print(f"  {chart_type}: {filepath}")

        print("数据可视化模块测试完成！")

    except Exception as e:
        print(f"测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
