<p align="center">
  <img src="./assets/readme/banner.png" width="100%" alt="Typeless 本地版 —— 按一下右 Alt 说话，文字直接落在光标处">
</p>

<div align="center">

[![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D6?style=flat-square&logo=windows&logoColor=white)]()
[![ASR](https://img.shields.io/badge/SenseVoice-CPU-00A6A6?style=flat-square)]()
[![LLM](https://img.shields.io/badge/Ollama-qwen2.5%3A7b-6E56CF?style=flat-square)]()
[![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square&logo=opensourceinitiative&logoColor=white)](./LICENSE)

</div>

---

## 1. 它是什么

按一下右 Alt 说话，再按一下，整理好的文字直接落在光标处。不用注册、不用订阅。

**识别和润色都在本机跑。** 语音识别走 SenseVoice（CPU），文字润色走本机 Ollama（qwen2.5:7b），请求只到 `127.0.0.1:11434`，不出机器。

用系统自带或云端语音输入时，最难忍的三件事：

| 问题 | 这个项目怎么处理 |
|---|---|
| 口述出来是一坨——"嗯那个今天下午三点我们要不开个会吧" | 规则层删语气词 + 模型层断句分条 + 校验层防改原意，四层管线 |
| 你说的话要经别人的服务器 | ASR 和润色都在本机，连 `localhost` 都不出 |
| 中文专名错得离谱 | SenseVoice（"达摩院"不会变成"打磨院"）+ 可维护的热词表 |

实测延迟（i9-14900HX / RTX 4060 Laptop 8GB / Ollama 0.34.2 / qwen2.5:7b）：

| 环节 | 耗时 |
|---|---|
| SenseVoice 转写（5.5 秒音频） | **0.25 秒** |
| Ollama 润色（短句，模型常驻后） | **0.50 秒** |
| **端到端（短句）** | **0.75 秒** |

识别吃 CPU，润色吃 GPU——本项目的 onnxruntime 只有 CPU 执行器，显卡再好也不会让转写变快。

## 2. 效果预览

按下触发键后，屏幕底部居中浮出一个小胶囊：

<img width="367" height="91" alt="状态胶囊" src="https://github.com/user-attachments/assets/0cd7274e-0e1e-4ded-8f6b-fde7b7dd7c13" />

| 状态 | 显示 |
|---|---|
| 录音中 | 粉色圆点 + **实时音量条** + REC |
| 处理中 | 粉色 `processing...` |
| 已上屏 | 绿色 `done`，1.4 秒后自动消失 |
| 异常 | 浅红（`no audio` / `too short` / `blocked`） |

**音量条是关键**：它一动就说明麦克风真在收你的声音。之前踩过"录到了虚拟麦克风"的坑——对着麦克风说话、音量条纹丝不动，一眼就看出选错了设备。

只调外观不用跑整条链路：

```bash
python ui_preview.py      # 轮播四种状态 + 假音量动画
```

## 3. 它怎么做的

![一句话怎么变成上屏的文字](./assets/readme/flow.png)

1. **录音**：右 Alt 按下开始，再按结束。设备在启动时选一次，48kHz 起步。
2. **转写**：SenseVoice int8 跑在 CPU 上，10 秒语音约 1 秒出结果，自带标点。
3. **润色**：规则层删硬填充词 → qwen2.5:7b 断句分条修错字 → 校验层拦住"模型自己加词"。模型挂了自动降级成只做规则层，输出 `clean(no-llm)`。
4. **上屏**：逐字模拟键盘输入，落在你松手那一刻光标所在的位置。

文字出现在**松手时**的光标处——说完之前别切窗口，否则会跑到新窗口去。

| `OUTPUT_MODE` | 做法 | 适用 |
|---|---|---|
| `type`（默认） | 逐字模拟键盘输入，直接落在光标处 | 不碰剪贴板，最通用 |
| `paste` | 复制后模拟 Ctrl+V | 更快，但终端、部分编辑器里会失效 |

`type` 模式超过 `PASTE_THRESHOLD`（默认 50 字）会自动改用粘贴：逐字输入的速度跟字数成正比，几百字要一个个蹦好几秒。短句继续走 `type`，不动你的剪贴板。

## 4. 快速开始

### 4.1 前置条件

| 需要 | 说明 |
|---|---|
| Windows 10 / 11 | 右 Alt 靠 Win32 底层键盘钩子实现，其他平台没验证过 |
| Python 3.9+ | 必须带 tkinter（标准安装自带）。精简版 / 嵌入式发行版没有，胶囊会不显示 |
| SenseVoice 模型 | 约 230MB，`install.bat` 会自动下 |
| Ollama + qwen2.5:7b（可选） | 约 4.7GB。不装也能用，只是不断句、不修错字 |

显存不够 6GB 就换 `qwen2.5:3b`（约 2GB），然后改 `typeless_local.py` 里的 `OLLAMA_MODEL`。纯 CPU 也能跑，长段落要等 12 秒、冷启动 32 秒。

### 4.2 安装

从 [Releases](https://github.com/XHxh007/typeless-local/releases) 下 zip 解压，双击 `install.bat`。它做三件事：

1. 找一个**带 tkinter 的完整 Python**（先找 Anaconda / python.org 的安装，PATH 兜底）
2. 装依赖（清华源，失败自动回退官方源），装完真跑一次 import 自检——防止"装进了 A，启动时用的是 B"
3. 下 SenseVoice 模型到 `models/sense-voice/`（约 230MB，国内约 8 分钟；断了重跑会接着下）

模型没有打进发布包里，是脚本现下的：省 230MB 传输，也免得以后改一行代码就要重传一遍。

**手动安装**（非 Windows 或想自己控制每一步）：

```bash
pip install -r requirements.txt
python download_model.py
```

模型要落在下面这个位置：

```text
models/sense-voice/
├── model.int8.onnx
└── tokens.txt
```

来源：`csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17`（见 [sherpa-onnx 文档](https://k2-fsa.github.io/sherpa/onnx/sense-voice/index.html)）。国内直连 HuggingFace 会 502，`download_model.py` 走的是 hf-mirror。

### 4.3 启动与验证

```bash
python typeless_local.py
```

Windows 直接双击 `start_typeless.bat`——它自动找 Python、自动起 Ollama、启动后把最近日志打出来。停止用 `kill_typeless.bat`。

看到这两行就可以用了：

```text
就绪 (共 3.4s)。触发键: Right Alt（右 Alt）
HOOK_STATUS=right_alt_ok
```

然后按右 Alt 说一句话，日志里应该出现：

```text
● 录音中... (再按一次 Right Alt（右 Alt） 结束)
○ 结束，4.1s 音频
  模式: clean | 转写 0.22s + 润色 2.32s = 2.55s
```

## 5. 命令与脚本

| 命令 | 做什么 |
|---|---|
| `python typeless_local.py` | 正常启动，常驻后台 |
| `python typeless_local.py --file your.wav` | 离线验证：跑一段 wav，不录音不上屏 |
| `python typeless_local.py --selftest` | 三步自测：麦克风 → 转写 → 输出 |
| `python typeless_local.py --keys` | 按键诊断（带时间戳），查热键为什么没反应 |
| `python ui_preview.py` | 胶囊外观预览，调 UI 用 |
| `start_typeless.bat` / `kill_typeless.bat` | 双击启动 / 双击停止 |

换键盘、改钩子代码之后，跑一次自动验证（不需要人按键）：

```bash
python test_hook_auto.py
```

```text
[1] 模拟按下【左 Alt】...  触发 0 次（期望 0）
[2] 模拟按下【右 Alt】...  触发 1 次（期望 1）
✔ 通过：只有右 Alt 触发，左 Alt 被正确忽略
```

改了 `polish.py` 就跑 `python test_regression.py`（49 条断言，不依赖网络）。全部测试脚本见 [docs/DESIGN.md](./docs/DESIGN.md#8-文件与测试)。

## 6. 配置与目录

所有旋钮都在源码顶部的常量区，改完要重启进程才生效。

| 参数 | 位置 | 怎么选 |
|---|---|---|
| `ASR_ENGINE` | typeless_local.py | `sensevoice`（默认）或 `whisper` |
| `OLLAMA_MODEL` | typeless_local.py | qwen2.5:7b 是「不改原意」的底线，别往下调 |
| `OUTPUT_MODE` / `PASTE_THRESHOLD` | typeless_local.py | `type` 为默认；超过 50 字自动切粘贴，嫌慢就调小 |
| `MIC_DEVICE` | typeless_local.py | `None` = 自动选（跳过虚拟设备）。选错了填设备名关键词 |
| `MIN_RMS` | typeless_local.py | 静音判定阈值。环境吵就调高，声音小就调低 |
| `MAX_SECONDS` | typeless_local.py | 单次录音上限，默认 120 秒 |
| `ENUM_SIGNALS` | polish.py | 触发分条的序号词表。**想让它少分条就删词** |
| `_MIN_ENUM_GAP` | polish.py | 序号词之间至少隔几个字才算"真在分类"（默认 2） |
| `HARD_FILLERS` | polish.py | 规则层直接删的词。**有歧义的别加**——"那个方案"的"那个"是实指 |
| `HOTWORDS` | asr.py | **唯一需要你手动维护的**。遇到识别错的专名往里加一条 |

```text
typeless-local/
├── typeless_local.py      # 主程序：热键、录音、上屏、日志
├── asr.py                 # ASR 适配层（SenseVoice / Whisper）+ 热词表
├── polish.py              # 四层润色管线
├── ui.py                  # 状态胶囊（tkinter，无额外依赖）
├── launch_typeless.py     # 脱离启动器：自动找 pythonw
├── install.py             # 一键安装的三步流程
├── download_model.py      # 模型下载（支持断点续传）
├── start_typeless.bat     # 双击启动
├── kill_typeless.bat      # 双击停止
├── assets/readme/         # README 配图（banner / flow）
├── docs/DESIGN.md         # 设计笔记：踩过的坑都在这里
└── models/sense-voice/    # 模型（约 228MB，不随仓库提供）
```

## 7. 设计取舍

**为什么是右 Alt。** 要一个"你永远不用、但一定顺手能按到"的键。右 Alt 在日常输入里几乎不被使用，同时落在拇指的自然位置。

**为什么用底层钩子而不是 `keyboard` 库。** `keyboard` 只给扫描码，左右 Alt 都是 56、左右 Ctrl 都是 29，物理上分不出左右——早期用 Right Ctrl 时左 Ctrl 也会误触发。精确区分得靠 `WH_KEYBOARD_LL` 里的扩展位标志。

**为什么是点击切换，不是按住说话。** 按住不放会重复触发，而 `keyup` 在部分键盘/驱动下会丢——丢了就永远等不到松开，热键直接卡死。点击式同时免疫这两个问题。

**为什么不让 LLM 删口水词。** 实测让模型做"删除"，它会重写：删掉"我觉得"让你的不确定变成确定结论，把"然后"偷换成"之后"。所以删除交给字符串替换，只把断句分条这类"重组"交给模型。

**为什么用 SenseVoice 而不是 Whisper。** 同一段中文，SenseVoice 0.30 秒全对、自带句号；whisper-small 3.49 秒，把"达摩院"听成"打磨院"，还不加标点。

每条背后的踩坑记录、报错原文、被证伪的假设，都在 [docs/DESIGN.md](./docs/DESIGN.md)。

## 8. 已知边界

- **模型常驻显存**：qwen2.5:7b 占约 4.7GB。别再同时开别的大模型，会挤到共享内存。
- **Ollama 不可用时降级**：只跑规则层（删语气词），不做断句分条，模式显示 `clean(no-llm)`。日志里有 `[降级]` 一行说明原因。
- **长段分条偶尔丢小修饰语**（实测丢过"时间上"）。校验层只拦置信度词和英文/数字，拦不住这类。介意就把 `mode` 固定成 `clean`。
- **"那个""就是"偶尔残留**：模型怕误删实义用法，会偏保守。
- **剪贴板只在长文本时被占用**：≤50 字走逐字输入，完全不碰剪贴板；超过则复制 + 模拟 Ctrl+V，1 秒后自动还原。
- **单次录音上限 120 秒**，没有 VAD 自动分段——一口气说太久会丢后半段。
- **拔耳机之后不会自动换麦**：录音流绑在启动时选中的设备上，设备消失后只能重启进程恢复。
- **只在 Windows 上测过**。右 Alt 靠 Win32 钩子，Linux / macOS 没验证。

## 9. 手动排查

### 9.1 按右 Alt 没反应

先确认进程还活着。`pythonw` 无窗口运行，死了看不出任何迹象。三个手段：

1. **心跳**：日志里每 5 分钟一条 `[心跳] 存活 HH:MM:SS`。没有新心跳 = 进程死了。
2. **启动状态**：日志搜 `HOOK_STATUS=`。`right_alt_ok` 正常，`keyboard_fallback` 说明钩子没装上。
3. **进程列表**：`tasklist /FI "IMAGENAME eq pythonw.exe"`。

### 9.2 改了代码没生效

`pythonw.exe` 常驻内存，**改完代码不重启，跑的还是旧代码**。这是最容易踩的坑：改了热键逻辑，按新键没反应，其实是老进程还在响应老键。

标准流程：双击 `kill_typeless.bat` → 双击 `start_typeless.bat`。

### 9.3 只有胶囊、没有字

| 日志 | 原因 | 怎么办 |
|---|---|---|
| `⚠ 录音流没送来任何数据` | 设备被拔了（耳机 / 蓝牙断开 / 睡眠唤醒） | 重启进程，它会重选麦克风 |
| `[降级] 模型调用失败` | Ollama 没起，或者被系统代理挡了（502） | 确认 `ollama list` 通，代理设置见 DESIGN.md 第 3.5 节 |
| `(x.xxs 太短，忽略)` | 按得太快，低于 `MIN_SECONDS` 0.35 秒 | 说长一点 |

### 9.4 卸载

1. 双击 `kill_typeless.bat`
2. 删掉整个项目文件夹
3. 想连模型一起清掉：`ollama rm qwen2.5:7b`
4. 设过开机自启就把 `shell:startup` 里的快捷方式删掉

## 10. 常见问题

**会偷偷联网吗？** 不会。唯一的网络请求是 `127.0.0.1:11434`（你本机的 Ollama）。装的时候会下 pip 包和模型，那之后就没有外发流量了。

**开机自启怎么设？** 把 `start_typeless.bat` 的快捷方式丢进 `shell:startup`。

**管理员窗口里为什么打不出字？** 开机自启是普通权限，提权后的窗口收不到普通权限进程的模拟输入。要全场景可用就用管理员身份运行 `start_typeless.bat`。

**为什么非要双击 bat，不能用别的程序代启动？** 调用方的进程树可能按 Job Object 管理，会话结束时整个 job 被关掉，子进程跟着死，`DETACHED_PROCESS` 也逃不出 job。实测只有双击是可靠的。

**能不能调大 120 秒上限？** 能，改 `MAX_SECONDS`。但没做 VAD 分段，一口气说三分钟会有一段很长的静音被一起送进模型。

**两个 Alt 都会触发怎么回事？** 钩子没装上，退化成了 `keyboard` 库路径。看日志里的 `[!]` 警告。

## 11. License

[MIT](./LICENSE) © 2026 XHxh007

`polish.py` 的 prompt 设计（防注入标签与枚举编号规则）参考 [OpenTypeless](https://github.com/tover0314-w/opentypeless)，同为 MIT License，版权声明保留在源码与 LICENSE 中。
