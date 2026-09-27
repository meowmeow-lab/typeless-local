# -*- coding: utf-8 -*-
"""
脱离启动器 —— 挑一个能用的解释器，用 DETACHED_PROCESS 拉起 typeless_local.py。

## 为什么要脱离

`start /b` 会让子进程**共享父进程的控制台**。父 cmd 一退出、控制台关闭，
子进程就会收到 CTRL_CLOSE_EVENT 被直接杀掉。表现是：

    日志显示启动成功（有 HOOK_STATUS=right_alt_ok）
    → 过一会儿进程悄悄消失
    → 按热键完全没反应

同理，`pythonw xxx.py &`（shell 后台）也会随会话结束被回收。

DETACHED_PROCESS 让子进程不依附任何控制台，关掉启动窗口不影响它。

## 为什么还要挑解释器

机器上通常不止一个 Python。**用错那个的后果是静默崩溃**：

主程序在 `import sherpa_onnx` 的时候就挂了，而日志初始化写在
`if __name__ == "__main__"` 里面、比 import 更晚，所以**连一行日志都不会留下**。
用户看到的现象只有"双击了，热键没反应"——极难排查。

典型踩坑：PATH 里第一个 python 是某个精简环境（编辑器内置的、嵌入式分发版），
tkinter / sherpa_onnx 要什么没什么。

所以这里**不靠猜路径，让每个候选真跑一次 import 自检**，选第一个能用的。

用法（一般由 start_typeless.bat 调用）：

    python launch_typeless.py
    python launch_typeless.py --python "D:\\Python311\\python.exe"   # 手动指定
"""

import os
import shutil
import subprocess
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(BASE, "typeless_local.py")

DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_NO_WINDOW = 0x08000000

# 主程序 import 阶段需要的第三方库。缺任何一个都会在启动时直接崩掉。
# 顺序按"导入快慢"排：前面几个失败得快，能早点排除掉不能用的候选。
REQUIRED_MODULES = ("numpy", "sounddevice", "keyboard", "pyperclip", "sherpa_onnx")
_CHECK_CODE = "import " + ", ".join(REQUIRED_MODULES)

# py 启动器的文件名。**必须精确匹配**，不能用 startswith("py") ——
# "pythonw.exe" 也以 py 开头，会被误判成启动器而加上 -3 选项，
# 而 python 不认识 -3（报 "Unknown option: -3" 后立即退出，什么都不留）。
_PY_LAUNCHER = ("py", "py.exe", "pyw", "pyw.exe")

# 常见的 Python 安装位置。找不到能用的解释器时挨个探一遍。
COMMON_DIRS = [
    os.path.expanduser(r"~\anaconda3"),
    os.path.expanduser(r"~\miniconda3"),
    r"C:\ProgramData\anaconda3",
    r"C:\ProgramData\miniconda3",
    r"C:\Python313", r"C:\Python312", r"C:\Python311", r"C:\Python310",
    r"C:\Program Files\Python313", r"C:\Program Files\Python312",
    r"C:\Program Files\Python311",
    os.path.expanduser(r"~\AppData\Local\Programs\Python"),
]


def _has_deps(py_exe):
    """让这个解释器真跑一次 import，确认主程序的依赖都在。

    比"看路径猜"可靠得多 —— 同名同目录的 Python 也可能是个缺库的精简环境。
    """
    try:
        r = subprocess.run(
            [py_exe, "-c", _CHECK_CODE],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=60, creationflags=CREATE_NO_WINDOW,
        )
        return r.returncode == 0
    except Exception:
        return False


def _as_console_exe(path):
    """转成有控制台的 python.exe，用于跑 import 自检（pythonw 拿不到输出）。"""
    if not path or not os.path.isfile(path):
        return None
    d, n = os.path.split(path)
    low = n.lower()
    if low == "pythonw.exe":
        cand = os.path.join(d, "python.exe")
        return cand if os.path.isfile(cand) else None
    if low in ("pyw", "pyw.exe"):
        cand = os.path.join(d, "py.exe")
        return cand if os.path.isfile(cand) else path
    return path


def _as_windowless(py):
    """转成无窗口版，避免常驻工具挂着一个黑色控制台窗口。"""
    d, n = os.path.split(py)
    low = n.lower()
    if low == "python.exe":
        cand = os.path.join(d, "pythonw.exe")
        return cand if os.path.isfile(cand) else py
    if low in ("py", "py.exe"):
        cand = os.path.join(d, "pyw.exe")
        return cand if os.path.isfile(cand) else py
    return py


def _is_launcher(path):
    return os.path.basename(path).lower() in _PY_LAUNCHER


def _candidates(explicit=None):
    """按优先级枚举候选解释器。

    顺序：显式指定 → 调用方用的那个 → PATH → 常见安装位置。
    全部都会经过 _has_deps 过滤，所以顺序只影响"谁先被试到"，不影响正确性。
    """
    out = []

    def add(p):
        if p and p not in out:
            out.append(p)

    if explicit:
        add(explicit)

    # 调用方（start_typeless.bat）正在用的解释器：它至少能跑本脚本
    add(sys.executable)

    for name in ("python", "python3"):
        add(shutil.which(name))

    for d in COMMON_DIRS:
        add(os.path.join(d, "python.exe"))
        add(os.path.join(d, "py.exe"))
        if os.path.isdir(d):
            try:
                for sub in sorted(os.listdir(d), reverse=True):
                    add(os.path.join(d, sub, "python.exe"))
            except OSError:
                pass

    add(shutil.which("py"))
    return out


def find_pythonw(explicit=None):
    """挑一个**依赖齐全**的解释器。

    返回 (pythonw 路径, 试过的候选列表)。找不到时第一个元素为 None，
    调用方用第二个元素给出可读的报错。
    """
    tried = []
    for cand in _candidates(explicit):
        py = _as_console_exe(cand)
        if not py or py in tried:
            continue
        tried.append(py)
        if _has_deps(py):
            return _as_windowless(py), tried
    return None, tried


def already_running():
    """单实例探测。

    主程序自己用端口 8765 做锁（见 typeless_local.py 的 ensure_single_instance）。
    但这里**不能只看端口** —— 8765 是常见端口，可能被别的程序占着，那样
    会让启动器误判"已经在跑"而拒绝启动。

    所以两个条件同时满足才算已经在跑：
      1) 8765 端口被占
      2) 确实有 pythonw.exe 进程
    """
    import socket
    s = socket.socket()
    try:
        s.bind(("127.0.0.1", 8765))
    except OSError:
        pass
    else:
        s.close()
        return False

    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq pythonw.exe"],
            text=True, stderr=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW,
        )
        return "pythonw" in out.lower()
    except Exception:
        # 查不到进程就保守认为没在跑，让用户自己按热键验证
        return False


def main():
    argv = sys.argv[1:]
    explicit = None
    if "--python" in argv:
        i = argv.index("--python")
        explicit = argv[i + 1] if len(argv) > i + 1 else None

    if os.name != "nt":
        print("这个启动器只用于 Windows；其他平台直接 `python typeless_local.py`。")
        return 1

    if not os.path.isfile(SCRIPT):
        print(f"[ERROR] 找不到 {SCRIPT}")
        return 1

    pyw, tried = find_pythonw(explicit)
    if not pyw:
        print("[ERROR] 找不到依赖齐全的 Python 解释器，无法启动。")
        print()
        print(f"  需要的模块: {', '.join(REQUIRED_MODULES)}")
        print("  已检查过这些解释器（都不合格）:")
        for t in tried:
            print(f"    - {t}")
        print()
        if tried:
            print("  最快的修法：给其中一个装上依赖")
            print(f'    "{tried[0]}" -m pip install -r "{os.path.join(BASE, "requirements.txt")}"')
        print()
        print("  或者手动指定一个已经装好的解释器：")
        print('    python launch_typeless.py --python "你的\\python.exe"')
        return 1

    print(f"解释器: {pyw}")

    if already_running():
        print("TypelessLocal 已经在运行（端口 8765 被占且存在 pythonw 进程），不再启动第二个。")
        return 0

    cmd = [pyw, SCRIPT]
    if _is_launcher(pyw):
        # 只有 py 启动器需要显式版本号
        cmd = [pyw, "-3", SCRIPT]

    proc = subprocess.Popen(
        cmd,
        cwd=BASE,
        creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
    )
    print(f"已拉起 PID={proc.pid}（已脱离当前会话，关掉本窗口不影响它）")

    # 等几秒确认它没立刻退出，顺便让日志写完启动段
    time.sleep(5)
    code = proc.poll()
    if code is None:
        print("[OK] 进程存活。")
        return 0
    print(f"[FAIL] 进程已退出，code={code}。看 typeless.log 找原因。")
    return 2


if __name__ == "__main__":
    sys.exit(main())
