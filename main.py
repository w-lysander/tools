#!/usr/bin/env python3
"""
学习监督应用 - 主入口点

完整的Python学习监督应用程序，包含游戏化元素。
支持学习跟踪、目标管理、番茄工作法计时器、数据可视化等功能。

使用方法:
    python main.py                # 启动GUI界面
    python main.py --cli          # 启动命令行界面
    python main.py --help         # 显示帮助信息

作者: AI Assistant
版本: 1.0
"""

import sys
import argparse
import os
from pathlib import Path


def check_dependencies():
    """
    检查必要的依赖项

    Returns:
        bool: 所有依赖是否满足
    """
    required_modules = [
        'sqlite3',      # 内置
        'threading',    # 内置
        'json',         # 内置
        'subprocess',   # 内置
        'argparse',     # 内置
        'pathlib',      # 内置
        'datetime',     # 内置
        'time',         # 内置
    ]

    gui_modules = [
        'tkinter',      # GUI界面
    ]

    optional_modules = [
        'matplotlib',   # 可视化
    ]

    missing_required = []
    missing_gui = []
    missing_optional = []

    for module in required_modules:
        try:
            __import__(module)
        except ImportError:
            missing_required.append(module)

    for module in gui_modules:
        try:
            __import__(module)
        except ImportError:
            missing_gui.append(module)

    for module in optional_modules:
        try:
            __import__(module)
        except ImportError:
            missing_optional.append(module)

    if missing_required:
        print("❌ 缺少必要的依赖模块:")
        for module in missing_required:
            print(f"   - {module}")
        print("\n请安装必要的依赖后重试。")
        return False

    if missing_gui:
        print("⚠️  缺少GUI相关模块（GUI界面不可用）:")
        for module in missing_gui:
            print(f"   - {module} (用于图形界面)")
        print("可以使用 --cli 参数启动命令行界面\n")

    if missing_optional:
        print("⚠️  缺少可选的依赖模块（某些功能可能受限）:")
        for module in missing_optional:
            print(f"   - {module} (用于数据可视化)")
        print()

    return True


def check_python_version():
    """
    检查Python版本

    Returns:
        bool: 版本是否符合要求
    """
    if sys.version_info < (3, 8):
        print(f"❌ Python版本过低: {sys.version}")
        print("需要 Python 3.8 或更高版本")
        return False

    return True


def print_banner():
    """打印应用横幅"""
    banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                    🎓 学习监督应用 v1.0                      ║
    ║                                                              ║
    ║        让学习成为一种乐趣，通过游戏化机制提升效率！         ║
    ║                                                              ║
    ║  功能特性:                                                    ║
    ║  • 📚 学习会话跟踪和目标管理                                ║
    ║  • ⚔️  游戏化系统（XP、等级、怪物战斗）                     ║
    ║  • ⏱️  番茄工作法计时器                                     ║
    ║  • 📊 数据可视化和报告                                      ║
    ║  • 💻 代码执行器（支持Python、C、C++）                     ║
    ║  • 🔄 跨平台兼容（Windows、macOS、Linux）                  ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def print_usage_examples():
    """打印使用示例"""
    examples = """
使用示例:

1. 启动图形界面（推荐）:
   python main.py

2. 启动命令行界面:
   python main.py --cli

3. 查看帮助信息:
   python main.py --help

4. 直接运行模块:
   python -m study_tracker.main --cli

界面说明:
• GUI界面: 现代化的图形界面，适合日常使用
• CLI界面: 命令行菜单驱动界面，适合服务器环境或快速操作

首次使用:
1. 运行应用后输入用户名（新用户会自动创建）
2. 开始学习会话，积累XP并升级
3. 挑战怪物，体验游戏化学习
4. 查看数据报告，分析学习习惯

数据存储:
• 所有数据保存在本地SQLite数据库中
• 支持数据导入导出功能
• 图表和报告保存为PNG文件
    """
    print(examples)


def create_example_data():
    """
    创建示例数据（用于演示）

    Returns:
        bool: 是否成功创建示例数据
    """
    try:
        from data_manager import data_manager
        from gamification import gamification_engine
        from study_tracker import get_study_tracker

        print("正在创建示例数据...")

        # 创建示例用户
        user_id = data_manager.create_user("示例用户")
        gamification_engine.load_player("示例用户")

        # 获取学习跟踪器
        tracker = get_study_tracker(user_id)

        # 创建一些示例目标
        goals_data = [
            ("完成Python基础学习", "掌握Python编程基础知识", 20.0, "2024-12-31"),
            ("准备英语考试", "提高英语听说读写能力", 30.0, "2024-12-20"),
            ("学习数据结构", "掌握常见数据结构和算法", 25.0, None),
        ]

        for title, desc, hours, deadline in goals_data:
            tracker.create_goal(title, desc, hours, deadline)

        # 模拟一些学习会话
        subjects = ["Python编程", "英语", "数学", "数据结构"]
        import random
        from datetime import datetime, timedelta

        base_time = datetime.now() - timedelta(days=7)

        for i in range(15):
            subject = random.choice(subjects)
            session_time = base_time + timedelta(days=i//2, hours=random.randint(9, 18))

            # 模拟学习会话
            session = tracker.start_session(subject, f"第{i+1}次学习会话")

            # 等待一小段时间（模拟学习时间）
            import time
            time.sleep(0.01)

            # 结束会话
            duration = random.randint(15, 90)  # 15-90分钟
            tracker.end_session(f"完成了{duration}分钟的{subject}学习")

        print("✅ 示例数据创建完成！")
        print("   创建了示例用户、学习目标和学习记录")
        return True

    except Exception as e:
        print(f"❌ 创建示例数据失败: {e}")
        return False


def run_gui():
    """启动GUI界面"""
    try:
        import tkinter as tk
        from gui import StudyTrackerGUI

        print("正在启动图形界面...")
        root = tk.Tk()
        app = StudyTrackerGUI(root)
        root.mainloop()

    except ImportError as e:
        print("❌ Tkinter不可用，无法启动GUI界面")
        print(f"错误详情: {e}")
        print("\n安装Tkinter的方法:")
        print("  Ubuntu/Debian: sudo apt install python3-tk")
        print("  CentOS/RHEL: sudo yum install tkinter")
        print("  macOS: Tkinter通常与Python一起安装")
        print("  Windows: Tkinter包含在Python安装中")
        print("\n或者使用命令行界面: python3 main.py --cli")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 启动GUI界面失败: {e}")
        sys.exit(1)


def run_cli():
    """启动命令行界面"""
    try:
        from cli import CLI

        print("正在启动命令行界面...")
        cli = CLI()
        cli.run()

    except Exception as e:
        print(f"❌ 启动CLI界面失败: {e}")
        sys.exit(1)


def show_system_info():
    """显示系统信息"""
    print("系统信息:")
    print(f"  Python版本: {sys.version}")
    print(f"  平台: {sys.platform}")
    print(f"  可执行文件: {sys.executable}")
    print(f"  当前目录: {os.getcwd()}")

    # 检查依赖
    print("\n依赖检查:")

    dependencies = {
        'sqlite3': '数据存储',
        'tkinter': '图形界面',
        'matplotlib': '数据可视化',
        'subprocess': '代码执行',
        'threading': '多线程支持',
        'json': '数据序列化',
    }

    for module, purpose in dependencies.items():
        try:
            __import__(module)
            status = "✅ 可用"
        except ImportError:
            status = "❌ 不可用"

        print(f"  {module:<12} {status:<8} ({purpose})")

    # 检查编译器
    print("\n编译器检查:")
    compilers = {
        'python': 'Python解释器',
        'gcc': 'C编译器',
        'g++': 'C++编译器',
    }

    for compiler, description in compilers.items():
        try:
            import subprocess
            result = subprocess.run([compiler, '--version'] if compiler != 'python'
                                  else [sys.executable, '--version'],
                                  capture_output=True, timeout=5)
            status = "✅ 可用" if result.returncode == 0 else "❌ 不可用"
        except:
            status = "❌ 不可用"

        print(f"  {compiler:<8} {status:<8} ({description})")

    print()


def main():
    """主函数"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(
        description="学习监督应用 - 让学习成为一种乐趣",
        epilog="""
示例用法:
  python main.py              # 启动GUI界面
  python main.py --cli        # 启动命令行界面
  python main.py --demo       # 创建示例数据后启动GUI
  python main.py --info       # 显示系统信息
  python main.py --examples   # 显示详细使用示例
        """
    )

    parser.add_argument('--cli', action='store_true',
                       help='启动命令行界面')
    parser.add_argument('--demo', action='store_true',
                       help='创建示例数据后启动GUI')
    parser.add_argument('--info', action='store_true',
                       help='显示系统信息')
    parser.add_argument('--examples', action='store_true',
                       help='显示详细使用示例')

    args = parser.parse_args()

    # 显示横幅
    print_banner()

    # 检查Python版本
    if not check_python_version():
        sys.exit(1)

    # 检查依赖
    if not check_dependencies():
        sys.exit(1)

    # 处理不同模式
    if args.info:
        show_system_info()
        return

    if args.examples:
        print_usage_examples()
        return

    # 创建示例数据（如果请求）
    if args.demo:
        print("创建示例数据模式...")
        if not create_example_data():
            print("继续启动应用...")
        print()

    # 启动界面
    if args.cli:
        run_cli()
    else:
        run_gui()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 感谢使用学习监督应用！")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 应用运行时出现错误: {e}")
        print("请检查错误信息或联系技术支持")
        sys.exit(1)
