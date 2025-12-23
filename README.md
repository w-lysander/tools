# 🎓 学习监督应用 v1.0

一个功能完整的Python学习监督应用程序，包含游戏化元素，让学习成为一种乐趣！

## ✨ 功能特性

### 📚 学习会话跟踪和目标管理
- 实时学习会话跟踪（开始时间、结束时间、持续时间）
- 学习科目分类和笔记记录
- 学习目标设置和管理
- 进度监控和完成情况统计

### ⚔️ 游戏化系统（XP、等级、怪物战斗）
- 通过学习获得经验值（XP）
- 等级系统，支持玩家升级
- 虚拟怪物战斗机制
- 基于学习时间的伤害计算
- 激励性反馈和鼓励信息

### ⏱️ 番茄工作法计时器
- 工作/休息周期管理
- 自定义工作时长和休息时长
- 长休息周期设置
- 自动开始休息和工作
- 系统通知提醒

### 📊 数据可视化和报告
- 学习进度图表（每日学习时间）
- 科目学习分布饼图
- XP积累趋势图
- 学习习惯热力图
- 等级进度环形图

### 💻 代码执行器
- 支持Python、C、C++代码执行
- 安全的沙箱环境
- 语法检查功能
- 执行结果显示和错误处理

### 🔄 跨平台兼容
- 支持Windows、macOS、Linux
- 本地SQLite数据库存储
- JSON格式数据导入导出

## 🚀 快速开始

### 环境要求
- Python 3.8+
- uv包管理器（推荐）
- 推荐安装matplotlib用于数据可视化
- Linux系统推荐安装tkinter用于GUI界面

### 使用uv设置虚拟环境

项目已包含完整的uv虚拟环境设置：

```bash
# 检查uv是否安装
which uv

# 如果未安装uv，请先安装
curl -LsSf https://astral.sh/uv/install.sh | sh

# 激活uv并创建虚拟环境（已完成）
source $HOME/.local/bin/uv
uv venv study_app_env

# 激活虚拟环境并安装依赖（已完成）
source study_app_env/bin/activate
uv pip install -r requirements.txt
```

### 快速启动

使用提供的启动脚本：

```bash
# Linux/macOS
./start.sh

# Windows
start.bat

# 或者手动启动
source study_app_env/bin/activate  # 激活虚拟环境
python3 main.py                    # 启动GUI界面
python3 main.py --cli             # 启动命令行界面
```

### 手动运行

```bash
# 激活虚拟环境
source study_app_env/bin/activate

# 启动GUI界面（推荐）
python3 main.py

# 启动命令行界面
python3 main.py --cli

# 显示系统信息
python3 main.py --info

# 创建示例数据后启动GUI
python3 main.py --demo

# 显示详细使用示例
python3 main.py --examples
```

### 系统依赖安装

某些功能需要系统级别的包：

```bash
# Ubuntu/Debian
sudo apt install python3-tk gcc g++

# CentOS/RHEL
sudo yum install tkinter gcc gcc-c++
```

## 📖 使用指南

### 首次使用
1. 运行应用后输入用户名（新用户会自动创建）
2. 开始学习会话，积累XP并升级
3. 挑战怪物，体验游戏化学习
4. 查看数据报告，分析学习习惯

### 主要功能

#### 学习会话
- 点击"开始学习"开始新的学习会话
- 选择学习科目并添加笔记
- 系统会自动计算学习时间和XP奖励
- 结束会话时会显示鼓励信息

#### 游戏化系统
- 查看当前等级和经验值
- 选择合适的怪物进行挑战
- 根据学习时间获得战斗伤害
- 击败怪物获得额外XP奖励

#### 番茄计时器
- 设置工作时长（默认25分钟）
- 设置休息时长（默认5分钟）
- 每4个工作周期后自动长休息（15分钟）
- 支持暂停和恢复功能

#### 数据报告
- 生成各种学习数据图表
- 查看学习统计摘要
- 导出数据为JSON格式
- 导入数据从其他设备

## 🏗️ 项目结构

```
学习监督应用/
├── main.py                 # 应用程序入口点
├── data_manager.py         # 数据管理模块
├── gamification.py         # 游戏化逻辑
├── study_tracker.py        # 学习跟踪功能
├── timer.py               # 番茄工作法计时器
├── visualizer.py          # 数据可视化
├── code_executor.py       # 代码执行器
├── cli.py                 # 命令行界面
├── gui.py                 # 图形用户界面
└── README.md             # 项目文档
```

## 🔧 技术栈

- **编程语言**: Python 3.8+
- **GUI框架**: Tkinter
- **数据存储**: SQLite
- **图表绘制**: Matplotlib
- **系统集成**: subprocess、threading
- **跨平台**: pathlib、os

## 📋 系统要求

### 必需依赖
- sqlite3 (内置)
- threading (内置)
- json (内置)
- subprocess (内置)
- argparse (内置)

### 可选依赖
- tkinter (GUI界面)
- matplotlib (数据可视化)

### 编译器支持
- Python (内置)
- GCC (C编译器)
- G++ (C++编译器)

## 🐛 故障排除

### GUI界面无法启动
```bash
# Ubuntu/Debian
sudo apt install python3-tk

# CentOS/RHEL
sudo yum install tkinter
```

### 图表功能不可用
```bash
pip install matplotlib
```

### 编译器不可用
```bash
# Ubuntu/Debian
sudo apt install gcc g++

# CentOS/RHEL
sudo yum install gcc gcc-c++
```

## 🤝 贡献指南

欢迎提交问题和功能请求！

## 📄 许可证

本项目采用MIT许可证。

## 👨‍💻 作者

AI Assistant - 完整的学习监督应用实现

---

**让学习成为一种乐趣，通过游戏化机制提升效率！** 🚀
