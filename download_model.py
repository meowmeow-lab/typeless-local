# -*- coding: utf-8 -*-
"""下载 SenseVoice 模型到 models/sense-voice/。

特性：
- 断点续传：中断后重新运行会从断点接着下，不会从头开始
- 双镜像回退：hf-mirror 优先（国内直连 HF 常 502），失败再试官方源
- 绕过系统代理：本机下载不该走 http_proxy（曾因此报 502 Bad Gateway）

用法：
    python download_model.py
"""

import os
import sys
import urllib.error
import urllib.request

REPO = "csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"
FILES = ["model.int8.onnx", "tokens.txt"]
MIRRORS = [
    "https://hf-mirror.com",
    "https://huggingface.co",
]

BASE = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(BASE, "models", "sense-voice")

# urllib 默认会读 http_proxy 环境变量和 Windows 注册表里的系统代理设置。
# 下载本机文件时被送去代理会直接 502 —— 显式绕开。
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def human(n):
    return "%.1f MB" % (n / 1048576.0)


def fetch(url, target):
    """下载 url 到 target，已存在的字节视为断点。返回 True 表示完整拿到。"""
    have = os.path.getsize(target) if os.path.isfile(target) else 0
    req = urllib.request.Request(url)
    if have:
        req.add_header("Range", "bytes=%d-" % have)

    try:
        resp = _OPENER.open(req, timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 416:          # 已经下完了，重下没有意义
            return True
        return False
    except Exception:
        return False

    if have and resp.status == 206:
        total = int(resp.headers.get("Content-Length") or 0) + have
        mode, done = "ab", have
    else:                          # 服务器不支持续传，只能从头来
        total = int(resp.headers.get("Content-Length") or 0)
        mode, done = "wb", 0

    with resp, open(target, mode) as f:
        while True:
            chunk = resp.read(262144)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            pct = (done * 100.0 / total) if total else 0.0
            bar = "#" * int(pct / 4)
            sys.stdout.write("\r    [%-25s] %5.1f%%  %s" % (bar, pct, human(done)))
            sys.stdout.flush()
    sys.stdout.write("\n")
    return True


def main():
    os.makedirs(DEST, exist_ok=True)
    print("模型目录: %s" % DEST)

    for name in FILES:
        target = os.path.join(DEST, name)
        if os.path.isfile(target) and os.path.getsize(target) > 1024:
            print("  %s 已存在（%s），跳过" % (name, human(os.path.getsize(target))))
            continue

        print("  下载 %s ..." % name)
        ok = False
        for mirror in MIRRORS:
            url = "%s/%s/resolve/main/%s" % (mirror, REPO, name)
            print("    源: %s" % mirror)
            if fetch(url, target):
                ok = True
                break
            print("    这个源不行，换下一个")

        if not ok:
            print("\n[X] %s 下载失败。" % name)
            print("    可以手动下载后放到这个位置：")
            print("      %s" % target)
            print("    下载地址（任选一个）：")
            for mirror in MIRRORS:
                print("      %s/%s/resolve/main/%s" % (mirror, REPO, name))
            return 1

    print("\n[OK] 模型就绪。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
