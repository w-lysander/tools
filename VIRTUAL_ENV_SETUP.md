# 🔧 虚拟环境设置指南

## 使用uv创建虚拟环境

本项目已使用uv成功创建虚拟环境并安装所需依赖。

## 📁 环境结构

```
学习监督应用/
├── study_app_env/          # 虚拟环境目录
│   ├── bin/               # 可执行文件
│   ├── lib/               # Python库
│   └── pyvenv.cfg         # 环境配置
├── main.py                # 应用程序入口
├── requirements.txt       # 依赖列表
└── ...                    # 其他项目文件
```

## 🚀 使用虚拟环境

### 激活虚拟环境

```bash
# Linux/macOS
source study_app_env/bin/activate

# Windows (PowerShell)
.\study_app_env\Scripts\Activate.ps1

# Windows (Command Prompt)
study_app_env\Scripts\activate.bat
```

### 运行应用程序

```bash
# 激活虚拟环境后
python3 main.py              # 启动GUI界面（如果可用）
python3 main.py --cli        # 启动命令行界面
python3 main.py --info       # 查看系统信息
python3 main.py --demo       # 创建示例数据后启动GUI
```

### 退出虚拟环境

```bash
deactivate
```

## 📦 已安装的包

当前虚拟环境中已安装以下包：

- **matplotlib 3.10.8** - 数据可视化
- **numpy 2.4.0** - 数值计算
- **contourpy 1.3.3** - 轮廓计算
- **cycler 0.12.1** - 循环工具
- **fonttools 4.61.1** - 字体工具
- **kiwisolver 1.4.9** - 约束求解器
- **packaging 25.0** - 包管理
- **pillow 12.0.0** - 图像处理
- **pyparsing 3.3.1** - 解析器
- **python-dateutil 2.9.0** - 日期工具
- **six 1.17.0** - Python 2/3兼容性

## ⚠️ 系统依赖

某些功能需要系统级别的包：

### GUI界面支持
```bash
# Ubuntu/Debian
sudo apt install python3-tk

# CentOS/RHEL
sudo yum install tkinter
```

### 代码编译器
```bash
# Ubuntu/Debian
sudo apt install gcc g++

# CentOS/RHEL
sudo yum install gcc gcc-c++
```

## 🔄 更新依赖

如果需要更新依赖包：

```bash
# 激活虚拟环境
source study_app_env/bin/activate

# 更新requirements.txt中的包
uv pip install -r requirements.txt --upgrade

# 或者安装特定包
uv pip install matplotlib --upgrade
```

## 📊 验证环境

运行以下命令验证环境是否正确设置：

```bash
# 激活虚拟环境
source study_app_env/bin/activate

# 检查Python版本和路径
which python3
python3 --version

# 检查matplotlib
python3 -c "import matplotlib; print('matplotlib版本:', matplotlib.__version__)"

# 运行应用信息检查
python3 main.py --info
```

## 🛠️ 故障排除

### 虚拟环境无法激活
- 确保使用正确的激活命令
- 检查虚拟环境目录是否存在
- 尝试重新创建虚拟环境：`uv venv study_app_env`

### 包安装失败
- 检查网络连接
- 尝试更新uv：`uv self update`
- 手动安装：`uv pip install matplotlib`

### 应用程序无法启动
- 确保虚拟环境已激活
- 检查Python路径：`which python3`
- 运行依赖检查：`python3 main.py --info`

---

**提示**: 每次使用应用程序前，请先激活虚拟环境以确保使用正确的依赖版本。🎯
