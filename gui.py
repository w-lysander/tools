"""
图形用户界面模块 - 基于Tkinter的学习监督应用GUI

提供现代化的图形界面，支持所有核心功能
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import threading
import time
from datetime import datetime
from typing import Optional, Dict, Any
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import webbrowser

from data_manager import data_manager
from gamification import gamification_engine
from study_tracker import get_study_tracker
from timer import get_pomodoro_timer, format_time
from visualizer import study_visualizer
from code_executor import execute_code_snippet, Language


class StudyTrackerGUI:
    """
    学习监督应用GUI主类
    """

    def __init__(self, root: tk.Tk):
        """初始化GUI"""
        self.root = root
        self.root.title("🎓 学习监督应用")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)

        # 用户相关
        self.current_user: Optional[str] = None
        self.user_id: Optional[int] = None

        # 学习相关
        self.current_session_id: Optional[int] = None
        self.timer_running = False
        self.timer_seconds = 0

        # 界面组件
        self.notebook = None
        self.timer_label = None
        self.status_label = None
        self.chart_canvas = None

        # 定时器相关
        self.timer_thread: Optional[threading.Thread] = None
        self.timer_stop_event = threading.Event()

        # 初始化界面
        self._setup_ui()

        # 显示登录界面
        self._show_login()

    def _setup_ui(self):
        """设置主界面"""
        # 创建菜单栏
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="切换用户", command=self._show_login)
        file_menu.add_command(label="导出数据", command=self._export_data)
        file_menu.add_command(label="导入数据", command=self._import_data)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self._quit)

        # 工具菜单
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="工具", menu=tools_menu)
        tools_menu.add_command(label="代码执行器", command=self._show_code_executor)
        tools_menu.add_command(label="生成报告", command=self._generate_report)

        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于", command=self._show_about)

        # 状态栏
        self.status_label = tk.Label(self.root, text="就绪", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X)

        # 主容器
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 计时器显示
        timer_frame = ttk.Frame(main_frame)
        timer_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(timer_frame, text="番茄计时器:", font=('Arial', 12, 'bold')).pack(side=tk.LEFT)
        self.timer_label = ttk.Label(timer_frame, text="00:00", font=('Arial', 20, 'bold'),
                                   foreground='red')
        self.timer_label.pack(side=tk.LEFT, padx=(10, 0))

        # 计时器控制按钮
        timer_buttons_frame = ttk.Frame(timer_frame)
        timer_buttons_frame.pack(side=tk.RIGHT)

        ttk.Button(timer_buttons_frame, text="开始工作", command=self._start_work_timer).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(timer_buttons_frame, text="开始休息", command=self._start_break_timer).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(timer_buttons_frame, text="暂停", command=self._pause_timer).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(timer_buttons_frame, text="停止", command=self._stop_timer).pack(side=tk.LEFT)

        # 选项卡
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # 创建各个选项卡
        self._create_study_tab()
        self._create_goals_tab()
        self._create_gamification_tab()
        self._create_reports_tab()

    def _create_study_tab(self):
        """创建学习选项卡"""
        study_frame = ttk.Frame(self.notebook)
        self.notebook.add(study_frame, text="📚 学习会话")

        # 分割面板
        paned = ttk.PanedWindow(study_frame, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # 左侧控制面板
        control_frame = ttk.Frame(paned)
        paned.add(control_frame, weight=1)

        # 会话控制
        session_group = ttk.LabelFrame(control_frame, text="会话控制", padding=10)
        session_group.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(session_group, text="学习科目:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.subject_var = tk.StringVar()
        ttk.Entry(session_group, textvariable=self.subject_var).grid(row=0, column=1, sticky=tk.EW, pady=2)

        ttk.Label(session_group, text="学习笔记:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.notes_var = tk.StringVar()
        ttk.Entry(session_group, textvariable=self.notes_var).grid(row=1, column=1, sticky=tk.EW, pady=2)

        buttons_frame = ttk.Frame(session_group)
        buttons_frame.grid(row=2, column=0, columnspan=2, pady=10)

        ttk.Button(buttons_frame, text="开始学习", command=self._start_study_session).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(buttons_frame, text="暂停学习", command=self._pause_study_session).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(buttons_frame, text="恢复学习", command=self._resume_study_session).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(buttons_frame, text="结束学习", command=self._end_study_session).pack(side=tk.LEFT)

        # 当前会话信息
        info_group = ttk.LabelFrame(control_frame, text="当前会话", padding=10)
        info_group.pack(fill=tk.X, pady=(10, 0))

        self.session_info_text = tk.Text(info_group, height=8, wrap=tk.WORD, state=tk.DISABLED)
        scrollbar = ttk.Scrollbar(info_group, command=self.session_info_text.yview)
        self.session_info_text.config(yscrollcommand=scrollbar.set)

        self.session_info_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 右侧历史记录
        history_frame = ttk.Frame(paned)
        paned.add(history_frame, weight=1)

        ttk.Label(history_frame, text="学习历史", font=('Arial', 12, 'bold')).pack(pady=(0, 10))

        # 历史记录列表
        columns = ('科目', '开始时间', '时长', 'XP')
        self.history_tree = ttk.Treeview(history_frame, columns=columns, show='headings', height=15)

        for col in columns:
            self.history_tree.heading(col, text=col)
            self.history_tree.column(col, width=100)

        scrollbar = ttk.Scrollbar(history_frame, orient=tk.VERTICAL, command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=scrollbar.set)

        self.history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 刷新按钮
        ttk.Button(history_frame, text="刷新历史", command=self._refresh_study_history).pack(pady=10)

        # 配置网格权重
        session_group.columnconfigure(1, weight=1)

    def _create_goals_tab(self):
        """创建目标选项卡"""
        goals_frame = ttk.Frame(self.notebook)
        self.notebook.add(goals_frame, text="🎯 学习目标")

        # 分割面板
        paned = ttk.PanedWindow(goals_frame, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # 左侧目标管理
        manage_frame = ttk.Frame(paned)
        paned.add(manage_frame, weight=1)

        # 新目标表单
        form_group = ttk.LabelFrame(manage_frame, text="创建新目标", padding=10)
        form_group.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(form_group, text="目标标题:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.goal_title_var = tk.StringVar()
        ttk.Entry(form_group, textvariable=self.goal_title_var).grid(row=0, column=1, sticky=tk.EW, pady=2)

        ttk.Label(form_group, text="目标描述:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.goal_desc_var = tk.StringVar()
        ttk.Entry(form_group, textvariable=self.goal_desc_var).grid(row=1, column=1, sticky=tk.EW, pady=2)

        ttk.Label(form_group, text="目标时长(小时):").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.goal_hours_var = tk.StringVar()
        ttk.Entry(form_group, textvariable=self.goal_hours_var).grid(row=2, column=1, sticky=tk.EW, pady=2)

        ttk.Label(form_group, text="截止日期:").grid(row=3, column=0, sticky=tk.W, pady=2)
        self.goal_deadline_var = tk.StringVar()
        ttk.Entry(form_group, textvariable=self.goal_deadline_var).grid(row=3, column=1, sticky=tk.EW, pady=2)

        ttk.Button(form_group, text="创建目标", command=self._create_goal).grid(row=4, column=0, columnspan=2, pady=10)

        # 右侧目标列表
        list_frame = ttk.Frame(paned)
        paned.add(list_frame, weight=1)

        ttk.Label(list_frame, text="目标列表", font=('Arial', 12, 'bold')).pack(pady=(0, 10))

        # 目标列表
        columns = ('标题', '状态', '时长', '截止日期')
        self.goals_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)

        for col in columns:
            self.goals_tree.heading(col, text=col)
            self.goals_tree.column(col, width=120)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.goals_tree.yview)
        self.goals_tree.configure(yscrollcommand=scrollbar.set)

        self.goals_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 操作按钮
        buttons_frame = ttk.Frame(list_frame)
        buttons_frame.pack(pady=10)

        ttk.Button(buttons_frame, text="标记完成", command=self._complete_goal).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(buttons_frame, text="刷新列表", command=self._refresh_goals).pack(side=tk.LEFT)

        # 配置网格权重
        form_group.columnconfigure(1, weight=1)

    def _create_gamification_tab(self):
        """创建游戏化选项卡"""
        game_frame = ttk.Frame(self.notebook)
        self.notebook.add(game_frame, text="⚔️ 游戏化系统")

        # 玩家信息面板
        info_frame = ttk.Frame(game_frame)
        info_frame.pack(fill=tk.X, pady=(0, 10))

        self.player_info_text = tk.Text(info_frame, height=6, wrap=tk.WORD, state=tk.DISABLED)
        scrollbar = ttk.Scrollbar(info_frame, command=self.player_info_text.yview)
        self.player_info_text.config(yscrollcommand=scrollbar.set)

        self.player_info_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 战斗区域
        battle_frame = ttk.LabelFrame(game_frame, text="怪物挑战", padding=10)
        battle_frame.pack(fill=tk.BOTH, expand=True)

        # 怪物选择和战斗
        monster_frame = ttk.Frame(battle_frame)
        monster_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(monster_frame, text="选择怪物:").pack(side=tk.LEFT)
        self.monster_var = tk.StringVar()
        self.monster_combo = ttk.Combobox(monster_frame, textvariable=self.monster_var, state='readonly')
        self.monster_combo.pack(side=tk.LEFT, padx=(10, 0))

        ttk.Button(monster_frame, text="刷新怪物", command=self._refresh_monsters).pack(side=tk.LEFT, padx=(10, 0))

        # 战斗控制
        control_frame = ttk.Frame(battle_frame)
        control_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Label(control_frame, text="学习时间(分钟):").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.battle_minutes_var = tk.StringVar(value="30")
        ttk.Entry(control_frame, textvariable=self.battle_minutes_var, width=10).grid(row=0, column=1, sticky=tk.W, pady=5)

        ttk.Button(control_frame, text="开始战斗", command=self._start_battle).grid(row=0, column=2, padx=(20, 0))

        # 战斗结果显示
        result_frame = ttk.Frame(battle_frame)
        result_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        ttk.Label(result_frame, text="战斗结果:", font=('Arial', 10, 'bold')).pack(anchor=tk.W)

        self.battle_result_text = scrolledtext.ScrolledText(result_frame, height=8, wrap=tk.WORD)
        self.battle_result_text.pack(fill=tk.BOTH, expand=True)

        # 刷新玩家信息
        self._refresh_player_info()

    def _create_reports_tab(self):
        """创建报告选项卡"""
        reports_frame = ttk.Frame(self.notebook)
        self.notebook.add(reports_frame, text="📊 数据报告")

        # 控制面板
        control_frame = ttk.Frame(reports_frame)
        control_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(control_frame, text="生成每日学习图表", command=lambda: self._generate_chart('daily')).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(control_frame, text="生成科目分布图表", command=lambda: self._generate_chart('subjects')).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(control_frame, text="生成XP趋势图表", command=lambda: self._generate_chart('xp')).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(control_frame, text="生成综合报告", command=self._generate_comprehensive_report).pack(side=tk.LEFT)

        # 图表显示区域
        chart_frame = ttk.Frame(reports_frame)
        chart_frame.pack(fill=tk.BOTH, expand=True)

        # 图表画布容器
        self.chart_container = ttk.Frame(chart_frame)
        self.chart_container.pack(fill=tk.BOTH, expand=True)

        # 统计信息
        stats_frame = ttk.LabelFrame(reports_frame, text="学习统计", padding=10)
        stats_frame.pack(fill=tk.X, pady=(10, 0))

        self.stats_text = tk.Text(stats_frame, height=6, wrap=tk.WORD, state=tk.DISABLED)
        scrollbar = ttk.Scrollbar(stats_frame, command=self.stats_text.yview)
        self.stats_text.config(yscrollcommand=scrollbar.set)

        self.stats_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 刷新统计
        self._refresh_stats()

    def _show_login(self):
        """显示登录界面"""
        login_window = tk.Toplevel(self.root)
        login_window.title("用户登录")
        login_window.geometry("400x250")
        login_window.transient(self.root)
        login_window.grab_set()

        ttk.Label(login_window, text="🎓 学习监督应用", font=('Arial', 16, 'bold')).pack(pady=20)

        frame = ttk.Frame(login_window, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="用户名:").grid(row=0, column=0, sticky=tk.W, pady=5)
        username_var = tk.StringVar()
        username_entry = ttk.Entry(frame, textvariable=username_var)
        username_entry.grid(row=0, column=1, sticky=tk.EW, pady=5)
        username_entry.focus()

        def do_login():
            username = username_var.get().strip()
            if not username:
                messagebox.showerror("错误", "请输入用户名")
                return

            try:
                user_data = data_manager.get_user(username)

                if user_data:
                    self.user_id = user_data['id']
                    messagebox.showinfo("成功", f"欢迎回来，{username}！")
                else:
                    self.user_id = data_manager.create_user(username)
                    messagebox.showinfo("成功", f"用户 {username} 创建成功！")

                self.current_user = username
                gamification_engine.load_player(username)

                self.status_label.config(text=f"当前用户: {username}")
                login_window.destroy()

                # 刷新所有数据
                self._refresh_all()

            except Exception as e:
                messagebox.showerror("错误", f"登录失败: {e}")

        ttk.Button(frame, text="登录", command=do_login).grid(row=1, column=0, columnspan=2, pady=20)

        frame.columnconfigure(1, weight=1)

        # 绑定回车键
        login_window.bind('<Return>', lambda e: do_login())

    def _show_code_executor(self):
        """显示代码执行器"""
        code_window = tk.Toplevel(self.root)
        code_window.title("代码执行器")
        code_window.geometry("800x600")

        # 语言选择
        lang_frame = ttk.Frame(code_window, padding=10)
        lang_frame.pack(fill=tk.X)

        ttk.Label(lang_frame, text="编程语言:").pack(side=tk.LEFT)
        lang_var = tk.StringVar(value="python")
        lang_combo = ttk.Combobox(lang_frame, textvariable=lang_var,
                                values=["python", "c", "cpp"], state='readonly', width=10)
        lang_combo.pack(side=tk.LEFT, padx=(10, 0))

        # 代码输入
        code_frame = ttk.LabelFrame(code_window, text="代码", padding=10)
        code_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        code_text = scrolledtext.ScrolledText(code_frame, wrap=tk.NONE, font=('Consolas', 10))
        code_text.pack(fill=tk.BOTH, expand=True)

        # 示例代码按钮
        def insert_example():
            examples = {
                "python": 'print("Hello, World!")\nx = 5\ny = 10\nprint(f"x + y = {x + y}")',
                "c": '#include <stdio.h>\n\nint main() {\n    printf("Hello, C World!\\n");\n    int x = 5, y = 10;\n    printf("x + y = %d\\n", x + y);\n    return 0;\n}',
                "cpp": '#include <iostream>\n\nint main() {\n    std::cout << "Hello, C++ World!" << std::endl;\n    int x = 5, y = 10;\n    std::cout << "x + y = " << (x + y) << std::endl;\n    return 0;\n}'
            }
            code_text.delete(1.0, tk.END)
            code_text.insert(tk.END, examples[lang_var.get()])

        ttk.Button(lang_frame, text="插入示例", command=insert_example).pack(side=tk.RIGHT)

        # 输入数据
        input_frame = ttk.LabelFrame(code_window, text="输入数据（可选）", padding=10)
        input_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        input_text = scrolledtext.ScrolledText(input_frame, height=3, wrap=tk.NONE, font=('Consolas', 10))
        input_text.pack(fill=tk.X, expand=True)

        # 执行按钮和结果显示
        result_frame = ttk.LabelFrame(code_window, text="执行结果", padding=10)
        result_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        result_text = scrolledtext.ScrolledText(result_frame, wrap=tk.WORD, font=('Consolas', 10))
        result_text.pack(fill=tk.BOTH, expand=True)

        def execute():
            code = code_text.get(1.0, tk.END).strip()
            if not code:
                messagebox.showwarning("警告", "请输入代码")
                return

            input_data = input_text.get(1.0, tk.END).strip()
            language = lang_var.get()

            result_text.delete(1.0, tk.END)
            result_text.insert(tk.END, "执行中...\n")

            # 在后台线程中执行
            def run_execution():
                try:
                    from code_executor import execute_code_snippet
                    result = execute_code_snippet(code, language, input_data)

                    result_text.delete(1.0, tk.END)
                    result_text.insert(tk.END, str(result))

                except Exception as e:
                    result_text.delete(1.0, tk.END)
                    result_text.insert(tk.END, f"执行错误: {e}")

            threading.Thread(target=run_execution, daemon=True).start()

        ttk.Button(code_window, text="执行代码", command=execute).pack(pady=10)

    def _show_about(self):
        """显示关于信息"""
        about_text = """
学习监督应用 v1.0

一个功能完整的学习跟踪和游戏化应用，包含：

• 学习会话跟踪和目标管理
• 游戏化系统（XP、等级、怪物战斗）
• 番茄工作法计时器
• 数据可视化和报告
• 代码执行器（支持Python、C、C++）
• 跨平台兼容

技术栈：
• Python 3.8+
• Tkinter (GUI)
• SQLite (数据存储)
• Matplotlib (图表)

作者: AI Assistant
        """
        messagebox.showinfo("关于", about_text.strip())

    # 学习相关方法
    def _start_study_session(self):
        """开始学习会话"""
        if not self.user_id:
            messagebox.showwarning("警告", "请先登录")
            return

        subject = self.subject_var.get().strip()
        if not subject:
            messagebox.showwarning("警告", "请输入学习科目")
            return

        notes = self.notes_var.get().strip()

        try:
            tracker = get_study_tracker(self.user_id)
            session = tracker.start_session(subject, notes)

            messagebox.showinfo("成功", f"学习会话已开始：{subject}")
            self._refresh_session_info()

        except Exception as e:
            messagebox.showerror("错误", f"开始会话失败: {e}")

    def _pause_study_session(self):
        """暂停学习会话"""
        if not self.user_id:
            return

        tracker = get_study_tracker(self.user_id)
        if tracker.pause_session():
            messagebox.showinfo("成功", "学习会话已暂停")
            self._refresh_session_info()
        else:
            messagebox.showwarning("警告", "没有活跃的会话")

    def _resume_study_session(self):
        """恢复学习会话"""
        if not self.user_id:
            return

        tracker = get_study_tracker(self.user_id)
        if tracker.resume_session():
            messagebox.showinfo("成功", "学习会话已恢复")
            self._refresh_session_info()
        else:
            messagebox.showwarning("警告", "没有暂停的会话")

    def _end_study_session(self):
        """结束学习会话"""
        if not self.user_id:
            return

        notes = self.notes_var.get().strip()

        tracker = get_study_tracker(self.user_id)
        session = tracker.end_session(notes)

        if session:
            messagebox.showinfo("成功",
                              f"学习会话已结束\n科目: {session.subject}\n时长: {session.duration_minutes}分钟\n获得XP: {session.xp_earned}")

            # 显示鼓励信息
            encouragement = gamification_engine.get_encouragement_message(session.xp_earned)
            messagebox.showinfo("🎉 恭喜！", encouragement)

            self._refresh_session_info()
            self._refresh_study_history()
            self._refresh_player_info()
        else:
            messagebox.showwarning("警告", "没有活跃的会话")

    # 目标相关方法
    def _create_goal(self):
        """创建学习目标"""
        if not self.user_id:
            return

        title = self.goal_title_var.get().strip()
        if not title:
            messagebox.showwarning("警告", "请输入目标标题")
            return

        description = self.goal_desc_var.get().strip()
        hours_str = self.goal_hours_var.get().strip()
        deadline = self.goal_deadline_var.get().strip()

        try:
            target_hours = float(hours_str) if hours_str else 0.0
        except ValueError:
            messagebox.showerror("错误", "目标时长必须是数字")
            return

        try:
            tracker = get_study_tracker(self.user_id)
            goal = tracker.create_goal(title, description, target_hours, deadline if deadline else None)

            messagebox.showinfo("成功", f"学习目标创建成功：{title}")

            # 清空表单
            self.goal_title_var.set("")
            self.goal_desc_var.set("")
            self.goal_hours_var.set("")
            self.goal_deadline_var.set("")

            self._refresh_goals()

        except Exception as e:
            messagebox.showerror("错误", f"创建目标失败: {e}")

    def _complete_goal(self):
        """完成目标"""
        selection = self.goals_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请选择要完成的目标")
            return

        item = self.goals_tree.item(selection[0])
        goal_id = item['values'][4]  # 假设ID在第5列

        try:
            tracker = get_study_tracker(self.user_id)
            tracker.update_goal_progress(goal_id, completed=True)

            messagebox.showinfo("成功", "目标标记为完成！")

            # 奖励XP
            gamification_engine.award_goal_achievement("normal")
            messagebox.showinfo("🎉 奖励", f"获得 {gamification_engine.XP_REWARDS['goal_achieved']} XP！")

            self._refresh_goals()
            self._refresh_player_info()

        except Exception as e:
            messagebox.showerror("错误", f"完成目标失败: {e}")

    # 游戏化相关方法
    def _start_battle(self):
        """开始战斗"""
        if not self.user_id:
            return

        monster_name = self.monster_var.get()
        if not monster_name:
            messagebox.showwarning("警告", "请选择怪物")
            return

        try:
            minutes = int(self.battle_minutes_var.get())
            if minutes <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("错误", "学习时间必须是正整数")
            return

        # 模拟战斗
        damage = gamification_engine.calculate_battle_damage(minutes, gamification_engine.player.level)

        self.battle_result_text.delete(1.0, tk.END)
        self.battle_result_text.insert(tk.END, f"战斗开始！\n")
        self.battle_result_text.insert(tk.END, f"你造成了 {damage} 点伤害\n")
        self.battle_result_text.insert(tk.END, f"战斗中...\n")

        # 简单的战斗模拟（实际应该有更复杂的逻辑）
        self.root.after(1000, lambda: self._complete_battle(damage))

    def _complete_battle(self, damage: int):
        """完成战斗"""
        # 假设伤害足够击败怪物
        xp_gained = 50  # 简化的XP奖励
        gamification_engine.award_xp(xp_gained)

        self.battle_result_text.insert(tk.END, f"\n🎉 战斗胜利！\n")
        self.battle_result_text.insert(tk.END, f"获得 {xp_gained} XP\n")

        encouragement = gamification_engine.get_encouragement_message(xp_gained)
        self.battle_result_text.insert(tk.END, f"\n💪 {encouragement}")

        self._refresh_player_info()

    # 计时器相关方法
    def _start_work_timer(self):
        """开始工作计时器"""
        if not self.user_id:
            return

        try:
            timer = get_pomodoro_timer(self.user_id)
            timer.start_work_session()
            self._start_timer_display()
            messagebox.showinfo("成功", "工作计时器已启动")
        except Exception as e:
            messagebox.showerror("错误", f"启动计时器失败: {e}")

    def _start_break_timer(self):
        """开始休息计时器"""
        if not self.user_id:
            return

        try:
            timer = get_pomodoro_timer(self.user_id)
            timer.start_break_session()
            self._start_timer_display()
            messagebox.showinfo("成功", "休息计时器已启动")
        except Exception as e:
            messagebox.showerror("错误", f"启动计时器失败: {e}")

    def _pause_timer(self):
        """暂停计时器"""
        if self.user_id:
            timer = get_pomodoro_timer(self.user_id)
            timer.pause_timer()

    def _stop_timer(self):
        """停止计时器"""
        if self.user_id:
            timer = get_pomodoro_timer(self.user_id)
            timer.stop_timer()
            self._stop_timer_display()

    def _start_timer_display(self):
        """开始计时器显示"""
        self.timer_running = True
        self._update_timer_display()

    def _stop_timer_display(self):
        """停止计时器显示"""
        self.timer_running = False
        self.timer_label.config(text="00:00")

    def _update_timer_display(self):
        """更新计时器显示"""
        if not self.timer_running or not self.user_id:
            return

        timer = get_pomodoro_timer(self.user_id)
        info = timer.get_timer_info()

        if info['state'] in ['work_running', 'break_running', 'long_break_running']:
            self.timer_label.config(text=format_time(info['remaining_seconds']))
            self.root.after(1000, self._update_timer_display)
        else:
            self._stop_timer_display()

    # 报告相关方法
    def _generate_chart(self, chart_type: str):
        """生成图表"""
        if not self.user_id:
            return

        try:
            # 清空之前的图表
            for widget in self.chart_container.winfo_children():
                widget.destroy()

            if chart_type == 'daily':
                filepath = study_visualizer.create_daily_study_chart(self.user_id)
            elif chart_type == 'subjects':
                filepath = study_visualizer.create_subject_breakdown_chart(self.user_id)
            elif chart_type == 'xp':
                filepath = study_visualizer.create_xp_progress_chart(self.user_id)

            # 显示图表
            fig = plt.Figure(figsize=(8, 6))
            ax = fig.add_subplot(111)

            if chart_type == 'daily':
                # 这里应该实际加载并显示图表，暂时显示占位符
                ax.text(0.5, 0.5, f'每日学习图表\n已保存至: {filepath}',
                       ha='center', va='center', transform=ax.transAxes)
            elif chart_type == 'subjects':
                ax.text(0.5, 0.5, f'科目分布图表\n已保存至: {filepath}',
                       ha='center', va='center', transform=ax.transAxes)
            elif chart_type == 'xp':
                ax.text(0.5, 0.5, f'XP趋势图表\n已保存至: {filepath}',
                       ha='center', va='center', transform=ax.transAxes)

            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')

            canvas = FigureCanvasTkAgg(fig, self.chart_container)
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
            canvas.draw()

            messagebox.showinfo("成功", f"图表已生成并保存至: {filepath}")

        except Exception as e:
            messagebox.showerror("错误", f"生成图表失败: {e}")

    def _generate_comprehensive_report(self):
        """生成综合报告"""
        if not self.user_id:
            return

        try:
            charts = study_visualizer.create_comprehensive_report(self.user_id)
            messagebox.showinfo("成功", f"综合报告已生成，共 {len(charts)} 个图表")
        except Exception as e:
            messagebox.showerror("错误", f"生成报告失败: {e}")

    # 数据导入导出
    def _export_data(self):
        """导出数据"""
        if not self.user_id:
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )

        if filepath:
            try:
                data_manager.export_data(self.user_id, filepath)
                messagebox.showinfo("成功", f"数据已导出至: {filepath}")
            except Exception as e:
                messagebox.showerror("错误", f"导出失败: {e}")

    def _import_data(self):
        """导入数据"""
        filepath = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )

        if filepath:
            try:
                new_user_id = data_manager.import_data(filepath)
                messagebox.showinfo("成功", "数据导入成功，请重新启动应用查看新数据")
            except Exception as e:
                messagebox.showerror("错误", f"导入失败: {e}")

    # 刷新方法
    def _refresh_all(self):
        """刷新所有数据"""
        self._refresh_session_info()
        self._refresh_study_history()
        self._refresh_goals()
        self._refresh_player_info()
        self._refresh_monsters()
        self._refresh_stats()

    def _refresh_session_info(self):
        """刷新会话信息"""
        if not self.user_id:
            return

        self.session_info_text.config(state=tk.NORMAL)
        self.session_info_text.delete(1.0, tk.END)

        tracker = get_study_tracker(self.user_id)
        session_info = tracker.get_current_session_info()

        if session_info:
            self.session_info_text.insert(tk.END,
                f"科目: {session_info['subject']}\n"
                f"开始时间: {session_info['start_time']}\n"
                f"已学习: {session_info['duration_minutes']} 分钟\n"
                f"状态: {session_info['state']}\n"
                f"笔记: {session_info['notes']}"
            )
        else:
            self.session_info_text.insert(tk.END, "当前没有活跃的学习会话")

        self.session_info_text.config(state=tk.DISABLED)

    def _refresh_study_history(self):
        """刷新学习历史"""
        if not self.user_id:
            return

        # 清空现有数据
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

        tracker = get_study_tracker(self.user_id)
        sessions = tracker.get_study_sessions()

        for session in sessions[:20]:  # 显示最近20条
            self.history_tree.insert('', tk.END, values=(
                session['subject'],
                session['start_time'].strftime('%m-%d %H:%M'),
                f"{session['duration_minutes']}min",
                session['xp_earned']
            ))

    def _refresh_goals(self):
        """刷新目标列表"""
        if not self.user_id:
            return

        # 清空现有数据
        for item in self.goals_tree.get_children():
            self.goals_tree.delete(item)

        tracker = get_study_tracker(self.user_id)
        goals = tracker.get_goals()

        for goal in goals:
            status = "✅ 已完成" if goal.completed else "⏳ 进行中"
            deadline_str = goal.deadline if goal.deadline else "无"
            self.goals_tree.insert('', tk.END, values=(
                goal.title,
                status,
                f"{goal.target_hours}h",
                deadline_str,
                goal.id  # 隐藏的ID列
            ))

    def _refresh_player_info(self):
        """刷新玩家信息"""
        self.player_info_text.config(state=tk.NORMAL)
        self.player_info_text.delete(1.0, tk.END)

        if gamification_engine.player:
            player = gamification_engine.player
            self.player_info_text.insert(tk.END,
                f"玩家: {player.username}\n"
                f"等级: {player.level}\n"
                f"经验值: {player.total_xp}\n"
                f"连续学习: {player.current_streak} 天\n"
                f"最长连续: {player.longest_streak} 天\n"
                f"升级进度: {player.xp_progress:.1%}"
            )
        else:
            self.player_info_text.insert(tk.END, "未加载玩家数据")

        self.player_info_text.config(state=tk.DISABLED)

    def _refresh_monsters(self):
        """刷新怪物列表"""
        monsters = gamification_engine.get_available_monsters()
        monster_names = [monster['name'] for monster in monsters]

        self.monster_combo['values'] = monster_names
        if monster_names:
            self.monster_combo.set(monster_names[0])

    def _refresh_stats(self):
        """刷新统计信息"""
        if not self.user_id:
            return

        self.stats_text.config(state=tk.NORMAL)
        self.stats_text.delete(1.0, tk.END)

        tracker = get_study_tracker(self.user_id)
        stats = tracker.get_study_stats()

        self.stats_text.insert(tk.END,
            f"总学习时间: {stats['total_hours']:.1f} 小时\n"
            f"学习会话数: {stats['session_count']} 次\n"
            f"平均会话时长: {stats['avg_session_minutes']:.1f} 分钟\n"
            f"最长会话: {stats['longest_session_minutes']} 分钟\n"
            f"目标完成率: {stats['goal_completion_rate']:.1%}\n"
            f"活动目标数: {stats['active_goals']} 个"
        )

        self.stats_text.config(state=tk.DISABLED)

    def _quit(self):
        """退出应用"""
        if messagebox.askyesno("确认退出", "确定要退出学习监督应用吗？"):
            self.root.quit()


def main():
    """主函数"""
    root = tk.Tk()
    app = StudyTrackerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
