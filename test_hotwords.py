# -*- coding: utf-8 -*-
"""热词替换的纯函数测试 —— 不调 ASR、不调模型，结果确定。

用法：python test_hotwords.py
"""
import sys

from asr import apply_hotwords

passed = failed = 0


def check(name, got, exp):
    global passed, failed
    if got == exp:
        passed += 1
        print(f"  ✓ {name}")
    else:
        failed += 1
        print(f"  ✗ {name}\n      期望 {exp!r}\n      实际 {got!r}")


print("=" * 60)
print("A. 大小写规范：ASR 输出的大小写统一成标准写法")
print("=" * 60)
check("rag -> RAG", apply_hotwords("用 rag 做检索"), "用 RAG 做检索")
check("Rag -> RAG", apply_hotwords("Rag 不错"), "RAG 不错")
check("react -> React", apply_hotwords("我在写 react 组件"), "我在写 React 组件")
check("qwen -> 保持小写标准", apply_hotwords("用 qwen 跑一下"), "用 qwen 跑一下")

print("\n" + "=" * 60)
print("B. 整词边界：长词里包含的短词不能被改")
print("=" * 60)
check("skiing 不动", apply_hotwords("我在 skiing"), "我在 skiing")
check("skis 不动", apply_hotwords("两副 skis"), "两副 skis")
check("skillful 不被 skill 误伤", apply_hotwords("很 skillful"), "很 skillful")
check("prompting 不被 prompt 误伤", apply_hotwords("还在 prompting"), "还在 prompting")
check("embeddings 不被 embedding 误伤", apply_hotwords("做 embeddings"), "做 embeddings")

print("\n" + "=" * 60)
print("C. 歧义词 ski：只有出现 AI 术语时才替换")
print("=" * 60)
check("单独 ski -> 保留（滑雪语境）", apply_hotwords("周末去 ski"), "周末去 ski")
check("ski + skill -> skill", apply_hotwords("写 ski 再写 skill"),
      "写 skill 再写 skill")
check("ski + rag -> skill", apply_hotwords("ski 和 rag 都要测"),
      "skill 和 RAG 都要测")
check("ski + 中文错法千问 -> skill", apply_hotwords("ski 接千问"),
      "skill 接qwen")
check("SKI 大写 + LLM -> skill", apply_hotwords("SKI 配 LLM"),
      "skill 配 LLM")

print("\n" + "=" * 60)
print("D. 安全错法：不是正常词的直接改")
print("=" * 60)
check("skil -> skill", apply_hotwords("刚说 skil"), "刚说 skill")
check("prom -> prompt", apply_hotwords("写 prom"), "写 prompt")
check("threejs -> Three.js", apply_hotwords("用 threejs 渲染"), "用 Three.js 渲染")
check(r"千问 -> qwen（中文无 \b）", apply_hotwords("千问模型"), "qwen模型")
check("千问在句中", apply_hotwords("我用千问和 skill"), "我用qwen和 skill")

print("\n" + "=" * 60)
print("E. 不连锁：一次 re.sub，改完的结果不会再被后面的规则改")
print("=" * 60)
check("skil 只改一次", apply_hotwords("skil"), "skill")
check("prom 只改一次", apply_hotwords("prom"), "prompt")
check("rag 只改一次", apply_hotwords("rag"), "RAG")
check("threejs 不二次变形", apply_hotwords("threejs"), "Three.js")

print("\n" + "=" * 60)
print("F. 中文连写边界：ASCII 边界，汉字不算单词字符")
print("=" * 60)
check("用blender做建模", apply_hotwords("用blender做建模"), "用Blender做建模")
check("打开unreal引擎", apply_hotwords("打开unreal引擎"), "打开Unreal引擎")
check("配urp管线", apply_hotwords("配urp管线"), "配URP管线")
check("skiing 仍不误伤（边界修复后回归）",
      apply_hotwords("我在 skiing"), "我在 skiing")
check("skillful 仍不误伤", apply_hotwords("很 skillful"), "很 skillful")
check("ski 单独仍保留", apply_hotwords("去 ski"), "去 ski")

print("\n" + "=" * 60)
print("G. 3D / 游戏引擎 / XR 专名")
print("=" * 60)
check("blender -> Blender", apply_hotwords("用 blender 建模"), "用 Blender 建模")
check("unreal engine -> Unreal Engine",
      apply_hotwords("用 unreal engine 做"), "用 Unreal Engine 做")
check("虚幻引擎保持不变（正常中文词）",
      apply_hotwords("虚幻引擎不错"), "虚幻引擎不错")
check("shader -> Shader", apply_hotwords("写 shader"), "写 Shader")
check("openxr -> OpenXR", apply_hotwords("基于 openxr"), "基于 OpenXR")
check("hand tracking -> Hand Tracking",
      apply_hotwords("做 hand tracking"), "做 Hand Tracking")
check("mrtk -> MRTK", apply_hotwords("用 mrtk 开发"), "用 MRTK 开发")

print("\n" + "=" * 60)
print("H. 大模型名 + 歧义词（cloud / Oops）")
print("=" * 60)
check("gpt-4o -> GPT-4o", apply_hotwords("用 gpt-4o"), "用 GPT-4o")
check("deepseek -> DeepSeek", apply_hotwords("试 deepseek"), "试 DeepSeek")
check("opus -> Opus", apply_hotwords("用 opus"), "用 Opus")
check("Oopstra -> Astra（非正常词，直接改）",
      apply_hotwords("用 Oopstra"), "用 Astra")
check("oopstra 小写 -> Astra",
      apply_hotwords("跑 oopstra"), "跑 Astra")
check("cloud 单独 -> 保留（云端语境）",
      apply_hotwords("存在 cloud 上"), "存在 cloud 上")
check("cloud computing -> 保留",
      apply_hotwords("搞 cloud computing"), "搞 cloud computing")
check("cloud + AI 术语 -> Claude",
      apply_hotwords("用 cloud 和 gpt-4o"), "用 Claude 和 GPT-4o")
check("Oops 单独 -> 保留（感叹词）",
      apply_hotwords("Oops 搞错了"), "Oops 搞错了")
check("Oops + AI 术语 -> Opus 5.5",
      apply_hotwords("Oops 接 Opus"), "Opus 5.5 接 Opus")

print("\n" + "=" * 60)
print("I. 日志里发现的真实错法")
print("=" * 60)
check("alarama -> Ollama（日志实测错法）",
      apply_hotwords("本地 alarama 那些信息"), "本地 Ollama 那些信息")

print()
print("=" * 60)
print(f"通过 {passed} / {passed + failed}")
print("=" * 60)
sys.exit(0 if failed == 0 else 1)
