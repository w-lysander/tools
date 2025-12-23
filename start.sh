#!/bin/bash

# 学习监督应用启动脚本
# 使用uv虚拟环境启动应用程序

echo "🎓 学习监督应用启动器"
echo "========================"

# 检查虚拟环境是否存在
if [ ! -d "study_app_env" ]; then
    echo "❌ 虚拟环境不存在，请先运行：uv venv study_app_env"
    exit 1
fi

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source study_app_env/bin/activate

# 检查Python路径
echo "📍 Python路径: $(which python3)"

# 显示菜单
echo ""
echo "请选择启动方式:"
echo "1. GUI界面（推荐）"
echo "2. 命令行界面"
echo "3. 显示系统信息"
echo "4. 创建示例数据后启动GUI"
echo "5. 显示使用帮助"
echo "0. 退出"
echo ""
read -p "请输入选择 (0-5): " choice

case $choice in
    1)
        echo "🚀 启动GUI界面..."
        python3 main.py
        ;;
    2)
        echo "🚀 启动命令行界面..."
        python3 main.py --cli
        ;;
    3)
        echo "ℹ️  显示系统信息..."
        python3 main.py --info
        ;;
    4)
        echo "🎮 创建示例数据后启动GUI..."
        python3 main.py --demo
        ;;
    5)
        echo "📖 显示使用帮助..."
        python3 main.py --examples
        ;;
    0)
        echo "👋 再见！"
        ;;
    *)
        echo "❌ 无效选择，请输入0-5之间的数字"
        ;;
esac

# 退出虚拟环境
deactivate
