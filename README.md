# Typeless Local

![Typeless 本地语音输入](assets/readme/banner.png)

Windows 本地语音输入工具：按一下右 Alt 开始说话，再按一下结束，识别并整理后的文字输入到当前光标位置。

语音识别使用 SenseVoice，文字整理可选本机 Ollama。安装依赖和下载模型需要网络；默认推理链路在本机运行。

## 安装

需要 Windows 10 / 11、带 tkinter 的 Python 3.9 或更新版本。

```bash
git clone https://github.com/meowmeow-lab/typeless-local.git
cd typeless-local
python -m pip install -r requirements.txt
python download_model.py
```

也可以在 Windows 双击 `install.bat` 安装依赖和识别模型。SenseVoice 模型存放在 `models/sense-voice/`，不随仓库提供。

如需模型辅助整理文字，另外安装 Ollama 并拉取默认模型：

```bash
ollama pull qwen2.5:7b
```

Ollama 不可用时退回规则清理，显示 `clean(no-llm)`。模型速度与显存占用取决于本机配置。

## 使用

```bash
python typeless_local.py
```

Windows 也可双击 `start_typeless.bat`，停止用 `kill_typeless.bat`。

1. 将光标放在需要输入的位置。
2. 按右 Alt 开始录音，观察状态胶囊与音量条。
3. 再按右 Alt 结束，等待文字输入。处理结束前不要切换目标窗口。

## 常用命令

| 命令 | 用途 |
| --- | --- |
| `python typeless_local.py --selftest` | 麦克风、识别与输出检查 |
| `python typeless_local.py --file your.wav` | 音频文件识别，不录音、不上屏 |
| `python typeless_local.py --keys` | 热键诊断 |
| `python ui_preview.py` | 状态胶囊预览 |
| `python test_regression.py` | 文字整理规则回归检查 |

## 配置与限制

`typeless_local.py` 顶部配置模型、麦克风与输出方式。默认最多录音 120 秒；短文本模拟键盘输入，超过 `PASTE_THRESHOLD`（默认 50 字）切换粘贴。修改源码配置后需要重启。

目前只验证 Windows。管理员窗口的输入权限、麦克风断开和模型不可用时的排查，见[详细使用说明](docs/USAGE.md)。实现取舍与测试记录见[设计文档](docs/DESIGN.md)。延迟取决于音频长度、模型冷热状态及硬件，旧测试数字不能视为通用性能保证。

## 来源与许可证

保留原项目的 [MIT License](LICENSE) 与 XHxh007 署名。`polish.py` 的部分提示词设计参考 [OpenTypeless](https://github.com/tover0314-w/opentypeless)，相关声明保留在源码与许可证中。
