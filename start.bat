@echo off
REM 学习监督应用启动脚本 (Windows)
REM 使用uv虚拟环境启动应用程序

echo 🎓 学习监督应用启动器
echo ========================

REM 检查虚拟环境是否存在
if not exist "study_app_env" (
    echo ❌ 虚拟环境不存在，请先运行：uv venv study_app_env
    pause
    exit /b 1
)

REM 激活虚拟环境
echo 🔧 激活虚拟环境...
call study_app_env\Scripts\activate.bat

REM 检查Python路径
echo 📍 Python路径: %PYTHONPATH%

REM 显示菜单
echo.
echo 请选择启动方式:
echo 1. GUI界面（推荐）
echo 2. 命令行界面
echo 3. 显示系统信息
echo 4. 创建示例数据后启动GUI
echo 5. 显示使用帮助
echo 0. 退出
echo.

set /p choice="请输入选择 (0-5): "

if "%choice%"=="1" (
    echo 🚀 启动GUI界面...
    python main.py
) else if "%choice%"=="2" (
    echo 🚀 启动命令行界面...
    python main.py --cli
) else if "%choice%"=="3" (
    echo ℹ️  显示系统信息...
    python main.py --info
) else if "%choice%"=="4" (
    echo 🎮 创建示例数据后启动GUI...
    python main.py --demo
) else if "%choice%"=="5" (
    echo 📖 显示使用帮助...
    python main.py --examples
) else if "%choice%"=="0" (
    echo 👋 再见！
) else (
    echo ❌ 无效选择，请输入0-5之间的数字
)

REM 退出虚拟环境
call deactivate
pause
