# -*- coding: utf-8 -*-
"""
ASR 引擎适配层：把 SenseVoice 和 faster-whisper 封装成同一套接口。

为什么默认用 SenseVoice：
- Whisper 对中文不加标点、专名容易错（实测"达摩院"→"打磨院"）
- SenseVoice 原生输出中文标点和数字规整（"十五六个"→"15~16个"），CPU 上快一个量级

用法：
    from asr import get_engine
    engine = get_engine("sensevoice")   # 或 "whisper"
    text = engine.transcribe(audio_float32, sample_rate)
"""

import os
import re
import time

# ---- 热词：ASR 常错的专有名词，转写后统一替换 ----
#
# 分成两张表，判据是"错法本身是不是一个正常英文词"：
#   TERMS      —— 错法不是正常词（skil/prom/千问），或者只是大小写不对（rag/RAG）。
#                这类直接改，不会误伤正常表达。
#   AMBIGUOUS  —— 错法本身是合法词（ski 是滑雪），只有整段出现 AI 术语时才改。
#                这样"我去 ski"不会被改成"我去 skill"。
#
# TERMS 的 key 是标准写法（含期望的大小写）。英文匹配忽略大小写，
# 统一输出 key 的形态 —— rag/Rag/RAG 都变成 RAG，不用逐条列。
# 中文错法不加 \b：Python 的 \w 认汉字，"千问模型"里"问"和"模"之间没有词边界。
#
# 维护时：遇到识别错的词，先看错法是不是正常词，再加到对应的表里。

TERMS = {
    # AI 概念
    "skill": ("skil",),
    "prompt": ("prom",),
    "agent": (),
    "RAG": (),
    "LLM": (),
    "MCP": (),
    "API": (),
    "SDK": (),
    "CLI": (),
    "token": (),
    "context": (),
    "embedding": (),
    "fine-tune": (),
    # 大模型 / AI 服务商
    "ChatGPT": (),
    "GPT-4o": (),
    "GPT-4": (),
    "GPT-3.5": (),
    "o1": (),
    "o3": (),
    "o4-mini": (),
    "Claude": (),
    "Opus": (),          # Claude Opus
    "Sonnet": (),        # Claude Sonnet
    "Gemini": (),
    "Astra": ("Oopstra",),     # Oopstra 是识别错法，不是正常词
    "DeepSeek": (),
    "Grok": (),
    "Llama": (),
    "Mistral": (),
    "Kimi": (),
    "GLM": (),
    "ERNIE": (),
    "Copilot": (),
    # 工具 / 框架
    "React": (),
    "Vite": (),
    "TypeScript": (),
    "Tailwind": (),
    "Motion": (),
    "GSAP": (),
    "Three.js": ("threejs",),
    "Unity": (),
    "PICO": (),
    "Ollama": ("alarama",),
    "qwen": ("千问",),
    "SenseVoice": (),
    "Whisper": (),
    "sherpa-onnx": (),
    "GitHub": (),
    "README": (),
    "Docker": (),
    "Node.js": (),
    "Python": (),
    "Plastic SCM": (),
    "DreamBubble": (),
    "Typeless": (),
    # 3D / 游戏引擎（你提的 Blender、虚幻引擎）
    "Blender": (),
    "Unreal Engine": (),
    "Unreal": (),
    "URP": (),          # Unity 的可编程渲染管线，毕设里在用
    "Shader": (),
    "Mesh": (),
    "Prefab": (),
    "Cinemachine": (),
    "FBX": (),
    "glTF": (),
    # 一体机 / XR（PICO、Unity 已在上方）
    "OpenXR": (),
    "Quest": (),
    "MRTK": (),
    "Passthrough": (),
    "Hand Tracking": (),
    "Eye Tracking": (),
}

AMBIGUOUS = {
    "ski": "skill",
    # cloud / Oops 都是正常英文词，只有同段出现 AI 术语时才改
    "cloud": "Claude",
    "Oops": "Opus 5.5",
}


def _pattern(s):
    r"""英文词加 ASCII 整词边界，中文错法不加。

    为什么不用 \b：Python 的 \w 认汉字，"用blender做建模"里 blender 前后
    都是汉字，\b 不成立，词表就白加了。改成只看 ASCII 字母数字做边界，
    中文连写能匹配，同时 skiing 里的 ski 仍不会被误伤（后面是 i）。
    """
    p = re.escape(s)
    if re.search(r"[\u4e00-\u9fff]", s):
        return p
    return r"(?<![A-Za-z0-9])" + p + r"(?![A-Za-z0-9])"


def _compile(pairs):
    """把 [(匹配写法, 输出写法)] 合成一个 alternation，一次 re.sub 做完。

    为什么不逐条 replace：逐条会有连锁 —— A 改成 B 后，B 又被后面的规则改成 C。
    一次 re.sub 每个位置只替换一次，杜绝连锁。
    """
    ordered = sorted(pairs, key=lambda kv: -len(kv[0]))  # 长词优先
    alts, reps = [], {}
    for i, (src, dst) in enumerate(ordered):
        name = f"w{i}"
        alts.append(f"(?P<{name}>{_pattern(src)})")
        reps[name] = dst
    return re.compile("|".join(alts), re.IGNORECASE), reps


def _variants(canon, wrongs):
    """标准写法 + 错法，都指向标准写法。"""
    return [(w, canon) for w in (canon, *wrongs)]


_SAFE_RE, _SAFE_REPS = _compile(
    [pair for canon, wrongs in TERMS.items() for pair in _variants(canon, wrongs)]
)

# 上下文信号：出现任意 TERMS 的标准写法或错法就算 AI 语境。
# 故意不含 AMBIGUOUS 的 key —— 否则 "我去 ski" 里的 ski 会自己给自己开绿灯。
_CONTEXT_RE, _ = _compile(
    [(w, w) for canon, wrongs in TERMS.items() for w in (canon, *wrongs)]
)

_AMB_RE, _AMB_REPS = _compile(list(AMBIGUOUS.items()))


def _sub(regex, reps, text):
    return regex.sub(lambda m: reps[m.lastgroup], text)


def apply_hotwords(text):
    # 先判上下文，再改安全词 —— 顺序不能反：判定必须用原始转写。
    ai_context = bool(_CONTEXT_RE.search(text))
    out = _sub(_SAFE_RE, _SAFE_REPS, text)
    if ai_context:
        out = _sub(_AMB_RE, _AMB_REPS, out)
    return out


# 模型路径基于本文件所在目录，不依赖当前工作目录（开机自启时工作目录是系统目录）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class SenseVoiceASR:
    name = "sensevoice"

    def __init__(self, model_dir=None, num_threads=8):
        import sherpa_onnx
        model_dir = model_dir or os.path.join(BASE_DIR, "models", "sense-voice")
        model = os.path.join(model_dir, "model.int8.onnx")
        if not os.path.isfile(model):
            raise FileNotFoundError(f"模型缺失: {model}")
        t0 = time.time()
        self.rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(
            model=model,
            tokens=os.path.join(model_dir, "tokens.txt"),
            num_threads=num_threads,
            use_itn=True,     # 数字规整：十五六个 -> 15~16个
            debug=False,
        )
        self.load_time = time.time() - t0

    def transcribe(self, audio, sample_rate):
        t0 = time.time()
        stream = self.rec.create_stream()
        stream.accept_waveform(sample_rate, audio)
        self.rec.decode_stream(stream)
        text = stream.result.text.strip()
        return apply_hotwords(text), time.time() - t0


class WhisperASR:
    name = "whisper"

    def __init__(self, size="small", device="cpu", compute_type="int8"):
        from faster_whisper import WhisperModel
        t0 = time.time()
        self.model = WhisperModel(size, device=device, compute_type=compute_type)
        self.load_time = time.time() - t0

    def transcribe(self, audio, sample_rate):
        t0 = time.time()
        segs, _ = self.model.transcribe(audio, language="zh", vad_filter=True)
        text = "".join(s.text for s in segs).strip()
        return apply_hotwords(text), time.time() - t0


def get_engine(kind="sensevoice", **kw):
    if kind == "sensevoice":
        return SenseVoiceASR(**kw)
    if kind == "whisper":
        return WhisperASR(**kw)
    raise ValueError(f"未知引擎: {kind}")
