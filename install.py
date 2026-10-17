# -*- coding: utf-8 -*-
"""Typeless 本地版的安装步骤。

为什么逻辑不写在 install.bat 里：
cmd 读取 .bat 时按系统代码页（中文 Windows 是 GBK）解析，而文件是 UTF-8，
中文字节会被拆错、把换行一起吞掉，结果半行中文被当成命令执行（实测报
"'t' is not recognized as an internal or external command"）。
chcp 65001 只影响输出，不影响读文件。所以 .bat 只负责找解释器，中文都放这里。
"""

import os
import subprocess
import sys

try:
    # line_buffering：把输出重定向到日志文件时，print 和子进程（pip、下载脚本）
    # 的输出是两条独立的管道。不按行刷新的话，pip 的进度会整段跑到本文的中文
    # 提示前面，别人贴日志过来就看不明白哪一步了。
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def call(args):
    return subprocess.call([PY] + args, cwd=BASE)


def main():
    print("=" * 46)
    print("  Typeless 本地版 - 安装")
    print("=" * 46)
    print("  Python: %s" % PY)

    # 和 README 里写的 3.9+ 保持一致；3.8 已经停止维护，没理由再放宽。
    if sys.version_info < (3, 9):
        print("\n[X] Python 版本低于 3.9（当前 %d.%d），换一个再试。"
              % sys.version_info[:2])
        return 1

    try:
        import tkinter  # noqa: F401
    except Exception:
        print("\n[!] 这个 Python 没有 tkinter，屏幕底部的状态胶囊不会显示。")
        print("    程序仍可用，只是你看不到录音状态。建议换 python.org 或 Anaconda 的完整版。")

    print("\n[1/3] 安装依赖（第一次会下载一些包）...")
    if call(["-m", "pip", "install", "-r", "requirements.txt",
             "-i", "https://pypi.tuna.tsinghua.edu.cn/simple"]) != 0:
        print("    清华源失败，改用默认源重试...")
        if call(["-m", "pip", "install", "-r", "requirements.txt"]) != 0:
            print("\n[X] 依赖安装失败，把上面的报错发出来。")
            return 1

    # 装完必须真跑一次 import。同名同目录的 Python 也可能用不上刚装的包，
    # 而这个检查和主程序启动时的自检是同一套判据，能提前发现「装错解释器」。
    print("\n    验证依赖能不能真的导入...")
    if call(["-c", "import numpy, sounddevice, keyboard, pyperclip, sherpa_onnx"]) != 0:
        print("\n[X] 依赖装了但导入失败。多半是你机器上有多个 Python：")
        print("    依赖装进了这个：%s" % PY)
        print("    但启动脚本不会选它。")
        print("    试试强制重装：")
        print('      "%s" -m pip install --force-reinstall -r requirements.txt' % PY)
        return 1

    print("\n[2/3] 下载语音模型（约 230MB，国内约 8 分钟；中断后重跑会接着下）")
    if call(["download_model.py"]) != 0:
        print("\n[X] 模型没下完。")
        return 1

    print("\n[3/3] 检查 Ollama（可选，只影响润色质量）")
    found = subprocess.call("where ollama", shell=True, cwd=BASE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if found != 0:
        print("    [!] 没装 Ollama。程序仍能用：会删掉语气词，但不会断句、修错字。")
        print("        想要完整效果：https://ollama.com 装好后运行  ollama pull qwen2.5:7b")
    else:
        print("    Ollama 已安装。")
        r = subprocess.run("ollama list", shell=True, cwd=BASE,
                           capture_output=True, text=True, errors="replace")
        if "qwen2.5" in (r.stdout or "").lower():
            print("    找到 qwen2.5 模型。")
        else:
            print("    [!] 还没有 qwen2.5 模型，运行:  ollama pull qwen2.5:7b")

    print("\n" + "=" * 46)
    print("  装好了。")
    print("  双击 start_typeless.bat 启动，")
    print("  按一下【右 Alt】开始说话，再按一下结束。")
    print("=" * 46)
    return 0


if __name__ == "__main__":
    sys.exit(main())
