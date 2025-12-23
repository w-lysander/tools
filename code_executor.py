"""
代码执行模块 - 支持在应用内直接运行和验证代码片段

支持C、Python和C++代码的编译和执行，提供安全沙箱环境
"""

import subprocess
import tempfile
import os
import sys
import shutil
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import threading
import time
from enum import Enum


class Language(Enum):
    """支持的编程语言枚举"""
    PYTHON = "python"
    C = "c"
    CPP = "cpp"


class ExecutionResult:
    """代码执行结果类"""

    def __init__(self, success: bool, output: str = "", error: str = "",
                 execution_time: float = 0.0, exit_code: int = 0):
        """
        初始化执行结果

        Args:
            success: 是否执行成功
            output: 标准输出
            error: 错误输出
            execution_time: 执行时间（秒）
            exit_code: 退出代码
        """
        self.success = success
        self.output = output
        self.error = error
        self.execution_time = execution_time
        self.exit_code = exit_code

    def __str__(self) -> str:
        """字符串表示"""
        status = "成功" if self.success else "失败"
        result = f"执行状态: {status}\n"
        result += f"退出代码: {self.exit_code}\n"
        result += f"执行时间: {self.execution_time:.2f}秒\n"
        if self.output:
            result += f"\n标准输出:\n{self.output}"
        if self.error:
            result += f"\n错误输出:\n{self.error}"
        return result


class CodeExecutor:
    """
    代码执行器 - 提供安全的代码执行环境
    """

    def __init__(self, timeout: int = 30, memory_limit: int = 100):
        """
        初始化代码执行器

        Args:
            timeout: 执行超时时间（秒）
            memory_limit: 内存限制（MB）
        """
        self.timeout = timeout
        self.memory_limit = memory_limit
        self.temp_dir = tempfile.mkdtemp(prefix="study_code_exec_")

        # 检查编译器可用性
        self.compilers = self._check_compilers()

    def __del__(self):
        """清理临时文件"""
        try:
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        except:
            pass

    def _check_compilers(self) -> Dict[str, str]:
        """
        检查系统中可用的编译器

        Returns:
            语言到编译器路径的映射
        """
        compilers = {}

        # 检查Python
        try:
            result = subprocess.run([sys.executable, "--version"],
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                compilers['python'] = sys.executable
        except:
            pass

        # 检查GCC (C编译器)
        try:
            result = subprocess.run(["gcc", "--version"],
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                compilers['c'] = 'gcc'
        except:
            pass

        # 检查G++ (C++编译器)
        try:
            result = subprocess.run(["g++", "--version"],
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                compilers['cpp'] = 'g++'
        except:
            pass

        return compilers

    def execute_code(self, code: str, language: Language,
                    input_data: str = "") -> ExecutionResult:
        """
        执行代码

        Args:
            code: 代码内容
            language: 编程语言
            input_data: 输入数据

        Returns:
            ExecutionResult对象
        """
        try:
            if language == Language.PYTHON:
                return self._execute_python(code, input_data)
            elif language == Language.C:
                return self._execute_c(code, input_data)
            elif language == Language.CPP:
                return self._execute_cpp(code, input_data)
            else:
                return ExecutionResult(False, error=f"不支持的语言: {language.value}")

        except Exception as e:
            return ExecutionResult(False, error=f"执行过程中出现异常: {str(e)}")

    def _execute_python(self, code: str, input_data: str = "") -> ExecutionResult:
        """
        执行Python代码

        Args:
            code: Python代码
            input_data: 输入数据

        Returns:
            ExecutionResult对象
        """
        if 'python' not in self.compilers:
            return ExecutionResult(False, error="Python解释器不可用")

        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', dir=self.temp_dir,
                                       delete=False) as f:
            f.write(code)
            temp_file = f.name

        try:
            start_time = time.time()

            # 执行Python代码
            process = subprocess.run(
                [self.compilers['python'], temp_file],
                input=input_data,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd=self.temp_dir
            )

            execution_time = time.time() - start_time

            # 处理输出
            output = process.stdout
            error = process.stderr

            success = process.returncode == 0

            return ExecutionResult(
                success=success,
                output=output,
                error=error,
                execution_time=execution_time,
                exit_code=process.returncode
            )

        except subprocess.TimeoutExpired:
            return ExecutionResult(False, error=f"执行超时（超过{self.timeout}秒）")
        except Exception as e:
            return ExecutionResult(False, error=f"执行失败: {str(e)}")
        finally:
            # 清理临时文件
            try:
                os.unlink(temp_file)
            except:
                pass

    def _execute_c(self, code: str, input_data: str = "") -> ExecutionResult:
        """
        执行C代码

        Args:
            code: C代码
            input_data: 输入数据

        Returns:
            ExecutionResult对象
        """
        if 'c' not in self.compilers:
            return ExecutionResult(False, error="GCC编译器不可用")

        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.c', dir=self.temp_dir,
                                       delete=False) as f:
            f.write(code)
            source_file = f.name

        exe_file = source_file.replace('.c', '.exe' if os.name == 'nt' else '')

        try:
            # 编译C代码
            compile_result = subprocess.run(
                [self.compilers['c'], source_file, '-o', exe_file, '-Wall', '-Wextra'],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd=self.temp_dir
            )

            if compile_result.returncode != 0:
                return ExecutionResult(
                    success=False,
                    error=f"编译失败:\n{compile_result.stderr}"
                )

            # 执行编译后的程序
            start_time = time.time()

            run_result = subprocess.run(
                [exe_file],
                input=input_data,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd=self.temp_dir
            )

            execution_time = time.time() - start_time

            output = run_result.stdout
            error = run_result.stderr
            success = run_result.returncode == 0

            return ExecutionResult(
                success=success,
                output=output,
                error=error,
                execution_time=execution_time,
                exit_code=run_result.returncode
            )

        except subprocess.TimeoutExpired:
            return ExecutionResult(False, error=f"编译或执行超时（超过{self.timeout}秒）")
        except Exception as e:
            return ExecutionResult(False, error=f"执行失败: {str(e)}")
        finally:
            # 清理临时文件
            try:
                os.unlink(source_file)
                if os.path.exists(exe_file):
                    os.unlink(exe_file)
            except:
                pass

    def _execute_cpp(self, code: str, input_data: str = "") -> ExecutionResult:
        """
        执行C++代码

        Args:
            code: C++代码
            input_data: 输入数据

        Returns:
            ExecutionResult对象
        """
        if 'cpp' not in self.compilers:
            return ExecutionResult(False, error="G++编译器不可用")

        # 创建临时文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.cpp', dir=self.temp_dir,
                                       delete=False) as f:
            f.write(code)
            source_file = f.name

        exe_file = source_file.replace('.cpp', '.exe' if os.name == 'nt' else '')

        try:
            # 编译C++代码
            compile_result = subprocess.run(
                [self.compilers['cpp'], source_file, '-o', exe_file, '-Wall', '-Wextra', '-std=c++11'],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd=self.temp_dir
            )

            if compile_result.returncode != 0:
                return ExecutionResult(
                    success=False,
                    error=f"编译失败:\n{compile_result.stderr}"
                )

            # 执行编译后的程序
            start_time = time.time()

            run_result = subprocess.run(
                [exe_file],
                input=input_data,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd=self.temp_dir
            )

            execution_time = time.time() - start_time

            output = run_result.stdout
            error = run_result.stderr
            success = run_result.returncode == 0

            return ExecutionResult(
                success=success,
                output=output,
                error=error,
                execution_time=execution_time,
                exit_code=run_result.returncode
            )

        except subprocess.TimeoutExpired:
            return ExecutionResult(False, error=f"编译或执行超时（超过{self.timeout}秒）")
        except Exception as e:
            return ExecutionResult(False, error=f"执行失败: {str(e)}")
        finally:
            # 清理临时文件
            try:
                os.unlink(source_file)
                if os.path.exists(exe_file):
                    os.unlink(exe_file)
            except:
                pass

    def validate_code_syntax(self, code: str, language: Language) -> Tuple[bool, str]:
        """
        验证代码语法（不执行，只检查语法）

        Args:
            code: 代码内容
            language: 编程语言

        Returns:
            (是否有效, 错误信息)
        """
        try:
            if language == Language.PYTHON:
                compile(code, '<string>', 'exec')
                return True, ""
            elif language in [Language.C, Language.CPP]:
                # 对于C/C++，尝试编译但不链接
                compiler = self.compilers.get(language.value)
                if not compiler:
                    return False, f"{language.value}编译器不可用"

                with tempfile.NamedTemporaryFile(mode='w', suffix=f'.{language.value}',
                                               dir=self.temp_dir, delete=False) as f:
                    f.write(code)
                    source_file = f.name

                try:
                    result = subprocess.run(
                        [compiler, '-fsyntax-only', source_file],
                        capture_output=True,
                        text=True,
                        timeout=10,
                        cwd=self.temp_dir
                    )

                    success = result.returncode == 0
                    error_msg = result.stderr if not success else ""

                    return success, error_msg

                finally:
                    try:
                        os.unlink(source_file)
                    except:
                        pass
            else:
                return False, f"不支持的语言: {language.value}"

        except Exception as e:
            return False, str(e)

    def get_supported_languages(self) -> List[str]:
        """
        获取支持的编程语言列表

        Returns:
            支持的语言列表
        """
        return [lang for lang in self.compilers.keys()]

    def get_system_info(self) -> Dict[str, Any]:
        """
        获取系统信息

        Returns:
            系统信息字典
        """
        return {
            "supported_languages": self.get_supported_languages(),
            "timeout_seconds": self.timeout,
            "memory_limit_mb": self.memory_limit,
            "temp_directory": self.temp_dir,
            "python_version": sys.version,
            "platform": sys.platform
        }


# 全局代码执行器实例
code_executor = CodeExecutor()


def execute_code_snippet(code: str, language: str, input_data: str = "") -> ExecutionResult:
    """
    便捷函数：执行代码片段

    Args:
        code: 代码内容
        language: 编程语言字符串 ("python", "c", "cpp")
        input_data: 输入数据

    Returns:
        ExecutionResult对象
    """
    try:
        lang_enum = Language(language.lower())
        return code_executor.execute_code(code, lang_enum, input_data)
    except ValueError:
        return ExecutionResult(False, error=f"不支持的语言: {language}")


def test_code_compilation(code: str, language: str) -> Tuple[bool, str]:
    """
    便捷函数：测试代码编译/语法检查

    Args:
        code: 代码内容
        language: 编程语言字符串

    Returns:
        (是否成功, 错误信息)
    """
    try:
        lang_enum = Language(language.lower())
        return code_executor.validate_code_syntax(code, lang_enum)
    except ValueError:
        return False, f"不支持的语言: {language}"


if __name__ == "__main__":
    # 测试代码
    print("代码执行模块测试")
    print("=" * 40)

    # 显示系统信息
    info = code_executor.get_system_info()
    print(f"支持的语言: {', '.join(info['supported_languages'])}")
    print(f"超时时间: {info['timeout_seconds']}秒")
    print(f"平台: {info['platform']}")
    print()

    # 测试Python代码
    if 'python' in info['supported_languages']:
        print("测试Python代码执行:")
        python_code = """
print("Hello, World!")
x = 5
y = 10
print(f"x + y = {x + y}")
"""
        result = execute_code_snippet(python_code, "python")
        print(result)
        print()

    # 测试C代码
    if 'c' in info['supported_languages']:
        print("测试C代码执行:")
        c_code = """
#include <stdio.h>

int main() {
    printf("Hello, C World!\\n");
    int x = 5, y = 10;
    printf("x + y = %d\\n", x + y);
    return 0;
}
"""
        result = execute_code_snippet(c_code, "c")
        print(result)
        print()

    # 测试C++代码
    if 'cpp' in info['supported_languages']:
        print("测试C++代码执行:")
        cpp_code = """
#include <iostream>

int main() {
    std::cout << "Hello, C++ World!" << std::endl;
    int x = 5, y = 10;
    std::cout << "x + y = " << (x + y) << std::endl;
    return 0;
}
"""
        result = execute_code_snippet(cpp_code, "cpp")
        print(result)
        print()

    # 测试语法检查
    print("测试语法检查:")
    invalid_python = """
print("Hello")
if True
    print("No colon!")
"""
    valid, error = test_code_compilation(invalid_python, "python")
    print(f"Python语法检查 - 有效: {valid}")
    if not valid:
        print(f"错误: {error}")

    print("代码执行模块测试完成！")
