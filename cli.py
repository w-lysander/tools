"""
命令行界面模块 - 提供菜单驱动的文本界面

支持所有学习监督应用功能的命令行操作
"""

import os
import sys
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
import time

from data_manager import data_manager
from gamification import gamification_engine
from study_tracker import get_study_tracker
from timer import get_pomodoro_timer, format_time
try:
    from visualizer import create_all_charts
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    def create_all_charts(*args, **kwargs):
        return {}
from code_executor import execute_code_snippet, test_code_compilation, Language


class CLI:
    """
    命令行界面类 - 管理用户交互和菜单导航
    """

    def __init__(self):
        """初始化CLI界面"""
        self.current_user: Optional[str] = None
        self.user_id: Optional[int] = None
        self.running = True

        # 菜单结构
        self.menus = {
            'main': self._main_menu,
            'study': self._study_menu,
            'goals': self._goals_menu,
            'gamification': self._gamification_menu,
            'timer': self._timer_menu,
            'reports': self._reports_menu,
            'code': self._code_menu,
            'settings': self._settings_menu
        }

        self.current_menu = 'main'

    def run(self):
        """运行CLI界面"""
        self._clear_screen()
        print("🎓 学习监督应用 - 命令行界面")
        print("=" * 50)

        # 用户登录
        if not self._login():
            return

        # 主循环
        while self.running:
            try:
                self._clear_screen()
                self.menus[self.current_menu]()
            except KeyboardInterrupt:
                print("\n\n感谢使用学习监督应用！")
                break
            except Exception as e:
                print(f"\n❌ 发生错误: {e}")
                input("按Enter键继续...")

    def _login(self) -> bool:
        """用户登录"""
        while True:
            self._clear_screen()
            print("🔐 用户登录")
            print("-" * 20)

            username = input("请输入用户名（新用户会自动创建）: ").strip()

            if not username:
                print("❌ 用户名不能为空")
                input("按Enter键重试...")
                continue

            try:
                # 尝试获取用户
                user_data = data_manager.get_user(username)

                if user_data:
                    self.user_id = user_data['id']
                    print(f"✅ 欢迎回来，{username}！")
                else:
                    # 创建新用户
                    self.user_id = data_manager.create_user(username)
                    print(f"✅ 新用户 {username} 创建成功！")

                self.current_user = username

                # 加载游戏化引擎
                gamification_engine.load_player(username)

                input("按Enter键进入主菜单...")
                return True

            except Exception as e:
                print(f"❌ 登录失败: {e}")
                input("按Enter键重试...")

    def _main_menu(self):
        """主菜单"""
        print("🏠 主菜单")
        print("=" * 30)
        print(f"当前用户: {self.current_user}")
        if gamification_engine.player:
            print(f"等级: {gamification_engine.player.level} | XP: {gamification_engine.player.total_xp}")
        print()

        options = {
            '1': ('学习会话', lambda: self._set_menu('study')),
            '2': ('学习目标', lambda: self._set_menu('goals')),
            '3': ('游戏化系统', lambda: self._set_menu('gamification')),
            '4': ('番茄计时器', lambda: self._set_menu('timer')),
            '5': ('数据报告', lambda: self._set_menu('reports')),
            '6': ('代码执行', lambda: self._set_menu('code')),
            '7': ('设置', lambda: self._set_menu('settings')),
            '0': ('退出', self._quit)
        }

        self._show_menu_options(options)

    def _study_menu(self):
        """学习菜单"""
        print("📚 学习会话管理")
        print("=" * 30)

        tracker = get_study_tracker(self.user_id)
        session_info = tracker.get_current_session_info()

        if session_info:
            print("当前会话状态:")
            print(f"  科目: {session_info['subject']}")
            print(f"  开始时间: {session_info['start_time']}")
            print(f"  持续时间: {session_info['duration_minutes']}分钟")
            print(f"  状态: {session_info['state']}")
            print()

        options = {
            '1': ('开始新会话', self._start_study_session),
            '2': ('暂停会话', lambda: self._pause_resume_session('pause')),
            '3': ('恢复会话', lambda: self._pause_resume_session('resume')),
            '4': ('结束会话', self._end_study_session),
            '5': ('查看学习历史', self._view_study_history),
            '6': ('学习统计', self._view_study_stats),
            '0': ('返回主菜单', lambda: self._set_menu('main'))
        }

        self._show_menu_options(options)

    def _goals_menu(self):
        """目标菜单"""
        print("🎯 学习目标管理")
        print("=" * 30)

        tracker = get_study_tracker(self.user_id)
        goals = tracker.get_goals(include_completed=False)

        if goals:
            print("当前目标:")
            for i, goal in enumerate(goals, 1):
                status = "✅" if goal.completed else "⏳"
                print(f"  {i}. {status} {goal.title}")
                print(f"     {goal.description}")
                if goal.deadline:
                    print(f"     截止日期: {goal.deadline}")
                print()
        else:
            print("暂无学习目标")
            print()

        options = {
            '1': ('创建新目标', self._create_goal),
            '2': ('查看所有目标', self._view_all_goals),
            '3': ('标记目标完成', self._complete_goal),
            '0': ('返回主菜单', lambda: self._set_menu('main'))
        }

        self._show_menu_options(options)

    def _gamification_menu(self):
        """游戏化菜单"""
        print("⚔️  游戏化系统")
        print("=" * 30)

        if gamification_engine.player:
            player = gamification_engine.player
            print(f"玩家: {player.username}")
            print(f"等级: {player.level}")
            print(f"经验值: {player.total_xp}")
            print(f"升级进度: {player.xp_progress:.1%}")
            print(f"连续学习: {player.current_streak}天")
            print(f"最长连续: {player.longest_streak}天")
            print()

            # 显示升级进度
            xp_needed = player.xp_for_next_level - (player.total_xp - (sum(100 + (i-1)*50 for i in range(1, player.level))))
            print(f"距离升级还需: {xp_needed} XP")
            print()

        options = {
            '1': ('查看可用怪物', self._view_monsters),
            '2': ('挑战怪物', self._battle_monster),
            '3': ('查看成就', self._view_achievements),
            '4': ('获取鼓励', self._get_encouragement),
            '0': ('返回主菜单', lambda: self._set_menu('main'))
        }

        self._show_menu_options(options)

    def _timer_menu(self):
        """计时器菜单"""
        print("⏱️  番茄工作法计时器")
        print("=" * 30)

        timer = get_pomodoro_timer(self.user_id)
        info = timer.get_timer_info()

        print(f"状态: {info['state']}")
        if info['remaining_seconds'] > 0:
            print(f"剩余时间: {format_time(info['remaining_seconds'])}")

        settings = info['settings']
        print(f"工作时长: {settings['work_duration']}分钟")
        print(f"休息时长: {settings['break_duration']}分钟")
        print(f"长休息时长: {settings['long_break_duration']}分钟")
        print(f"自动开始休息: {'是' if settings['auto_start_breaks'] else '否'}")
        print(f"自动开始工作: {'是' if settings['auto_start_works'] else '否'}")
        print()

        options = {
            '1': ('开始工作', self._start_work_timer),
            '2': ('开始休息', self._start_break_timer),
            '3': ('暂停/恢复', self._pause_resume_timer),
            '4': ('停止计时器', self._stop_timer),
            '5': ('修改设置', self._timer_settings),
            '0': ('返回主菜单', lambda: self._set_menu('main'))
        }

        self._show_menu_options(options)

    def _reports_menu(self):
        """报告菜单"""
        print("📊 数据报告")
        print("=" * 30)

        options = {
            '1': ('学习统计摘要', self._study_summary),
            '2': ('生成图表', self._generate_charts),
            '3': ('导出数据', self._export_data),
            '4': ('导入数据', self._import_data),
            '0': ('返回主菜单', lambda: self._set_menu('main'))
        }

        self._show_menu_options(options)

    def _code_menu(self):
        """代码执行菜单"""
        print("💻 代码执行")
        print("=" * 30)

        from code_executor import code_executor
        supported = code_executor.get_supported_languages()
        print(f"支持的语言: {', '.join(supported) if supported else '无'}")
        print()

        if not supported:
            print("❌ 系统未检测到任何编译器，请安装相应编译器后重试")
            input("按Enter键返回...")
            self._set_menu('main')
            return

        options = {
            '1': ('执行Python代码', lambda: self._execute_code('python')),
            '2': ('执行C代码', lambda: self._execute_code('c')),
            '3': ('执行C++代码', lambda: self._execute_code('cpp')),
            '4': ('语法检查', self._check_syntax),
            '0': ('返回主菜单', lambda: self._set_menu('main'))
        }

        self._show_menu_options(options)

    def _settings_menu(self):
        """设置菜单"""
        print("⚙️  设置")
        print("=" * 30)

        options = {
            '1': ('切换用户', self._switch_user),
            '2': ('清空数据', self._clear_data),
            '3': ('系统信息', self._system_info),
            '0': ('返回主菜单', lambda: self._set_menu('main'))
        }

        self._show_menu_options(options)

    # 学习会话相关方法
    def _start_study_session(self):
        """开始学习会话"""
        tracker = get_study_tracker(self.user_id)

        subject = input("请输入学习科目: ").strip()
        if not subject:
            print("❌ 科目不能为空")
            input("按Enter键继续...")
            return

        notes = input("请输入学习笔记（可选）: ").strip()

        session = tracker.start_session(subject, notes)
        print("✅ 学习会话已开始！")
        print(f"科目: {session.subject}")
        print(f"开始时间: {session.start_time}")

        input("按Enter键继续...")

    def _pause_resume_session(self, action: str):
        """暂停或恢复会话"""
        tracker = get_study_tracker(self.user_id)

        if action == 'pause':
            success = tracker.pause_session()
            message = "✅ 会话已暂停" if success else "❌ 没有活跃的会话可暂停"
        else:
            success = tracker.resume_session()
            message = "✅ 会话已恢复" if success else "❌ 没有暂停的会话可恢复"

        print(message)
        input("按Enter键继续...")

    def _end_study_session(self):
        """结束学习会话"""
        tracker = get_study_tracker(self.user_id)

        notes = input("请输入结束时的笔记（可选）: ").strip()

        session = tracker.end_session(notes)

        if session:
            print("✅ 学习会话已结束！")
            print(f"科目: {session.subject}")
            print(f"持续时间: {session.duration_minutes}分钟")
            print(f"获得XP: {session.xp_earned}")

            # 显示鼓励信息
            encouragement = gamification_engine.get_encouragement_message(
                session.xp_earned, leveled_up=False
            )
            print(f"\n💪 {encouragement}")
        else:
            print("❌ 没有活跃的会话")

        input("按Enter键继续...")

    def _view_study_history(self):
        """查看学习历史"""
        tracker = get_study_tracker(self.user_id)
        sessions = tracker.get_study_sessions()

        if not sessions:
            print("暂无学习记录")
        else:
            print(f"最近的学习记录（共{len(sessions)}条）:")
            print("-" * 60)
            for session in sessions[:10]:  # 显示最近10条
                print(f"科目: {session['subject']}")
                print(f"时间: {session['start_time']} - 持续{session['duration_minutes']}分钟")
                print(f"XP: {session['xp_earned']}")
                if session['notes']:
                    print(f"笔记: {session['notes']}")
                print("-" * 30)

        input("按Enter键继续...")

    def _view_study_stats(self):
        """查看学习统计"""
        tracker = get_study_tracker(self.user_id)
        stats = tracker.get_study_stats()

        print("📊 学习统计（最近30天）")
        print("=" * 40)
        print(f"总学习时间: {stats['total_hours']:.1f}小时")
        print(f"学习会话数: {stats['session_count']}")
        print(f"平均会话时长: {stats['avg_session_minutes']:.1f}分钟")
        print(f"最长会话: {stats['longest_session_minutes']}分钟")

        if stats['subject_stats']:
            print("\n科目分布:")
            for subject_stat in stats['subject_stats'][:5]:  # 显示前5个科目
                hours = subject_stat['minutes'] / 60
                print(f"  {subject_stat['subject']}: {hours:.1f}小时 ({subject_stat['sessions']}次)")

        input("按Enter键继续...")

    # 目标相关方法
    def _create_goal(self):
        """创建学习目标"""
        tracker = get_study_tracker(self.user_id)

        title = input("目标标题: ").strip()
        if not title:
            print("❌ 标题不能为空")
            input("按Enter键继续...")
            return

        description = input("目标描述: ").strip()
        target_hours = self._get_float_input("目标学习时长（小时）: ", 0)
        deadline = input("截止日期（YYYY-MM-DD，可选）: ").strip()
        deadline = deadline if deadline else None

        goal = tracker.create_goal(title, description, target_hours, deadline)
        print("✅ 学习目标创建成功！")

        input("按Enter键继续...")

    def _view_all_goals(self):
        """查看所有目标"""
        tracker = get_study_tracker(self.user_id)
        goals = tracker.get_goals(include_completed=True)

        if not goals:
            print("暂无学习目标")
        else:
            for goal in goals:
                status = "✅ 已完成" if goal.completed else "⏳ 进行中"
                print(f"\n{status}: {goal.title}")
                print(f"描述: {goal.description}")
                print(f"目标时长: {goal.target_hours}小时")
                if goal.deadline:
                    print(f"截止日期: {goal.deadline}")
                    if goal.days_remaining is not None:
                        if goal.days_remaining < 0:
                            print(f"⚠️  已过期 {-goal.days_remaining} 天")
                        else:
                            print(f"剩余: {goal.days_remaining} 天")

        input("按Enter键继续...")

    def _complete_goal(self):
        """完成目标"""
        tracker = get_study_tracker(self.user_id)
        goals = tracker.get_goals(include_completed=False)

        if not goals:
            print("暂无未完成的目标")
            input("按Enter键继续...")
            return

        print("选择要完成的目标:")
        for i, goal in enumerate(goals, 1):
            print(f"{i}. {goal.title}")

        choice = self._get_choice(len(goals))
        if choice is None:
            return

        selected_goal = goals[choice - 1]
        tracker.update_goal_progress(selected_goal.id, completed=True)

        print("✅ 目标标记为完成！")
        print(f"获得奖励XP: {gamification_engine.XP_REWARDS['goal_achieved']}")

        input("按Enter键继续...")

    # 游戏化相关方法
    def _view_monsters(self):
        """查看可用怪物"""
        monsters = gamification_engine.get_available_monsters()

        print("🏹 可用怪物:")
        print("-" * 40)
        for monster in monsters:
            print(f"名称: {monster['name']}")
            print(f"等级: {monster['level']}")
            print(f"生命: {monster['health']}")
            print(f"攻击: {monster['attack_power']}")
            print(f"奖励XP: {monster['xp_reward']}")
            print("-" * 20)

        input("按Enter键继续...")

    def _battle_monster(self):
        """挑战怪物"""
        # 这里简化实现，实际应该让用户选择怪物
        monsters = gamification_engine.get_available_monsters()
        if not monsters:
            print("暂无可挑战的怪物")
            input("按Enter键继续...")
            return

        monster = monsters[0]  # 选择第一个怪物
        print(f"挑战怪物: {monster['name']} (等级{monster['level']})")

        # 模拟学习时间作为战斗伤害
        study_minutes = self._get_int_input("输入你的学习时间（分钟）: ", 1, 300)
        if study_minutes is None:
            return

        damage = gamification_engine.calculate_battle_damage(study_minutes, gamification_engine.player.level)

        print(f"造成伤害: {damage}")

        # 执行战斗（这里简化，实际应该有战斗逻辑）
        print("⚔️ 战斗中...")
        time.sleep(1)

        # 模拟战斗结果
        if damage >= monster['health'] // 2:  # 如果伤害足够
            xp_gained = monster['xp_reward']
            gamification_engine.award_xp(xp_gained)

            print("🎉 战斗胜利！")
            print(f"获得XP: {xp_gained}")

            encouragement = gamification_engine.get_encouragement_message(xp_gained)
            print(f"💪 {encouragement}")
        else:
            print("💔 战斗失败，继续努力学习吧！")

        input("按Enter键继续...")

    def _view_achievements(self):
        """查看成就"""
        if gamification_engine.player:
            player = gamification_engine.player
            print(f"🏆 成就统计")
            print(f"当前等级: {player.level}")
            print(f"总经验值: {player.total_xp}")
            print(f"连续学习: {player.current_streak}天")
            print(f"最长连续: {player.longest_streak}天")

            # 计算升级进度
            progress = player.xp_progress * 100
            print(f"升级进度: {progress:.1f}%")
        else:
            print("未加载玩家数据")

        input("按Enter键继续...")

    def _get_encouragement(self):
        """获取鼓励"""
        from gamification import get_random_encouragement
        message = get_random_encouragement()
        print(f"💪 {message}")
        input("按Enter键继续...")

    # 计时器相关方法
    def _start_work_timer(self):
        """开始工作计时"""
        timer = get_pomodoro_timer(self.user_id)

        try:
            timer.start_work_session()
            print("✅ 工作计时器已启动")
        except RuntimeError as e:
            print(f"❌ {e}")

        input("按Enter键继续...")

    def _start_break_timer(self):
        """开始休息计时"""
        timer = get_pomodoro_timer(self.user_id)

        try:
            timer.start_break_session()
            print("✅ 休息计时器已启动")
        except RuntimeError as e:
            print(f"❌ {e}")

        input("按Enter键继续...")

    def _pause_resume_timer(self):
        """暂停/恢复计时器"""
        timer = get_pomodoro_timer(self.user_id)
        info = timer.get_timer_info()

        if info['state'] == 'paused':
            timer.resume_timer()
            print("✅ 计时器已恢复")
        else:
            timer.pause_timer()
            print("✅ 计时器已暂停")

        input("按Enter键继续...")

    def _stop_timer(self):
        """停止计时器"""
        timer = get_pomodoro_timer(self.user_id)
        timer.stop_timer()
        print("✅ 计时器已停止")
        input("按Enter键继续...")

    def _timer_settings(self):
        """计时器设置"""
        timer = get_pomodoro_timer(self.user_id)
        info = timer.get_timer_info()
        settings = info['settings']

        print("当前设置:")
        print(f"工作时长: {settings['work_duration']}分钟")
        print(f"休息时长: {settings['break_duration']}分钟")
        print(f"长休息时长: {settings['long_break_duration']}分钟")
        print(f"长休息周期: {settings['sessions_until_long_break']}个会话")
        print()

        new_settings = {}

        work_duration = self._get_int_input(f"工作时长（分钟，默认{settings['work_duration']}）: ", 1, 120)
        if work_duration is not None:
            new_settings['work_duration'] = work_duration

        break_duration = self._get_int_input(f"休息时长（分钟，默认{settings['break_duration']}）: ", 1, 60)
        if break_duration is not None:
            new_settings['break_duration'] = break_duration

        if new_settings:
            timer.update_settings(new_settings)
            print("✅ 设置已更新")

        input("按Enter键继续...")

    # 报告相关方法
    def _study_summary(self):
        """学习摘要"""
        tracker = get_study_tracker(self.user_id)
        stats = tracker.get_study_stats()

        print("📊 学习摘要报告")
        print("=" * 50)
        print(f"统计周期: 最近30天")
        print(f"总学习时间: {stats['total_hours']:.1f} 小时")
        print(f"学习会话数: {stats['session_count']} 次")
        print(f"平均会话时长: {stats['avg_session_minutes']:.1f} 分钟")
        print(f"最长会话: {stats['longest_session_minutes']} 分钟")

        if stats['goal_completion_rate'] > 0:
            print(f"目标完成率: {stats['goal_completion_rate']:.1%}")
        print(f"活动目标数: {stats['active_goals']}")

        print("\n科目学习时间排名:")
        for subject_stat in stats['subject_stats'][:5]:
            hours = subject_stat['minutes'] / 60
            print(f"  {subject_stat['subject']}: {hours:.1f}小时 ({subject_stat['sessions']}次)")
        input("按Enter键继续...")

    def _generate_charts(self):
        """生成图表"""
        print("正在生成图表...")
        try:
            charts = create_all_charts(self.user_id, "cli_charts")
            print("✅ 图表生成完成！")
            print(f"生成的文件: {list(charts.keys())}")

            # 尝试打开图表目录
            if os.path.exists("cli_charts"):
                print(f"图表保存在: {os.path.abspath('cli_charts')}")

        except Exception as e:
            print(f"❌ 图表生成失败: {e}")

        input("按Enter键继续...")

    def _export_data(self):
        """导出数据"""
        filename = input("请输入导出文件名（不含扩展名）: ").strip()
        if not filename:
            filename = f"study_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        export_path = f"{filename}.json"

        try:
            data_manager.export_data(self.user_id, export_path)
            print(f"✅ 数据已导出到: {export_path}")
        except Exception as e:
            print(f"❌ 导出失败: {e}")

        input("按Enter键继续...")

    def _import_data(self):
        """导入数据"""
        filepath = input("请输入要导入的文件路径: ").strip()

        if not os.path.exists(filepath):
            print("❌ 文件不存在")
            input("按Enter键继续...")
            return

        try:
            new_user_id = data_manager.import_data(filepath)
            print("✅ 数据导入成功！")
            print("建议重新启动应用以使用新数据")

        except Exception as e:
            print(f"❌ 导入失败: {e}")

        input("按Enter键继续...")

    # 代码执行相关方法
    def _execute_code(self, language: str):
        """执行代码"""
        print(f"💻 执行{language.upper()}代码")
        print("-" * 30)
        print("输入代码（输入空行结束）:")

        code_lines = []
        while True:
            line = input()
            if line == "":
                break
            code_lines.append(line)

        code = "\n".join(code_lines)

        if not code.strip():
            print("❌ 代码不能为空")
            input("按Enter键继续...")
            return

        input_data = input("输入数据（可选）: ").strip()

        print("\n执行中...")
        result = execute_code_snippet(code, language, input_data)

        print("\n执行结果:")
        print(str(result))

        input("按Enter键继续...")

    def _check_syntax(self):
        """语法检查"""
        print("🔍 代码语法检查")
        print("-" * 20)

        lang_input = input("选择语言 (python/c/cpp): ").strip().lower()
        if lang_input not in ['python', 'c', 'cpp']:
            print("❌ 不支持的语言")
            input("按Enter键继续...")
            return

        print("输入代码（输入空行结束）:")

        code_lines = []
        while True:
            line = input()
            if line == "":
                break
            code_lines.append(line)

        code = "\n".join(code_lines)

        if not code.strip():
            print("❌ 代码不能为空")
            input("按Enter键继续...")
            return

        valid, error = test_code_compilation(code, lang_input)

        if valid:
            print("✅ 语法正确")
        else:
            print("❌ 语法错误:")
            print(error)

        input("按Enter键继续...")

    # 设置相关方法
    def _switch_user(self):
        """切换用户"""
        if self._login():
            print("✅ 用户切换成功")

    def _clear_data(self):
        """清空数据"""
        confirm = input("⚠️  确定要清空所有数据吗？这将不可恢复！(输入'YES'确认): ").strip()

        if confirm == 'YES':
            # 这里应该实现数据清空功能
            print("❌ 数据清空功能暂未实现")
        else:
            print("操作已取消")

        input("按Enter键继续...")

    def _system_info(self):
        """系统信息"""
        from code_executor import code_executor

        print("🖥️  系统信息")
        print("=" * 30)
        print(f"Python版本: {sys.version}")
        print(f"平台: {sys.platform}")
        print(f"当前用户: {self.current_user}")

        code_info = code_executor.get_system_info()
        print(f"支持的编程语言: {', '.join(code_info['supported_languages'])}")
        print(f"执行超时: {code_info['timeout_seconds']}秒")

        input("按Enter键继续...")

    # 工具方法
    def _show_menu_options(self, options: Dict[str, tuple]):
        """显示菜单选项"""
        for key, (description, _) in options.items():
            print(f"{key}. {description}")

        print()
        choice = input("请选择操作: ").strip()

        if choice in options:
            options[choice][1]()
        elif choice == '':
            pass  # 空输入，重新显示菜单
        else:
            print("❌ 无效选择")
            input("按Enter键继续...")

    def _set_menu(self, menu_name: str):
        """设置当前菜单"""
        self.current_menu = menu_name

    def _quit(self):
        """退出应用"""
        self.running = False
        print("\n感谢使用学习监督应用！再见！")

    def _clear_screen(self):
        """清屏"""
        os.system('cls' if os.name == 'nt' else 'clear')

    def _get_int_input(self, prompt: str, min_val: int = None, max_val: int = None) -> Optional[int]:
        """获取整数输入"""
        while True:
            try:
                value = input(prompt).strip()
                if value == '':
                    return None
                int_value = int(value)
                if min_val is not None and int_value < min_val:
                    print(f"❌ 值不能小于{min_val}")
                    continue
                if max_val is not None and int_value > max_val:
                    print(f"❌ 值不能大于{max_val}")
                    continue
                return int_value
            except ValueError:
                print("❌ 请输入有效的整数")

    def _get_float_input(self, prompt: str, min_val: float = None) -> Optional[float]:
        """获取浮点数输入"""
        while True:
            try:
                value = input(prompt).strip()
                if value == '':
                    return None
                float_value = float(value)
                if min_val is not None and float_value < min_val:
                    print(f"❌ 值不能小于{min_val}")
                    continue
                return float_value
            except ValueError:
                print("❌ 请输入有效的数字")

    def _get_choice(self, max_choice: int) -> Optional[int]:
        """获取选择输入"""
        choice = self._get_int_input("请选择: ", 1, max_choice)
        return choice


if __name__ == "__main__":
    # CLI测试
    cli = CLI()
    cli.run()
