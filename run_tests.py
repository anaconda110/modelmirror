#!/usr/bin/env python3
"""
Ollama 模型能力批量测试脚本

用法:
    python3 run_tests.py --models models.txt --prompts prompts/ --output results/

功能:
    - 遍历 models.txt 中的每个模型 × prompts/ 下的每道题
    - 调用 Ollama API，记录响应、计时、token 统计
    - 结果按模型保存为 JSON，便于后续分析

知识点讲解:
    - 本脚本演示了 LLM 应用的核心循环：构建 payload → 发请求 → 解析响应 → 存结果
    - 使用标准库 urllib（无需额外依赖），展示最小化 API 调用
    - temperature=0 确保结果可复现（消除随机性）
"""

import json
import time
import os
import sys
import argparse
import urllib.request
import urllib.error
from pathlib import Path

# 尝试导入 yaml（用于读取题库）
try:
    import yaml
except ImportError:
    print("❌ 需要 PyYAML：pip install pyyaml")
    sys.exit(1)

# Ollama API 地址（本地默认端口）
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")

# 超时设置（秒）—— 大模型推理可能需要较长时间
TIMEOUT = int(os.environ.get("OLLAMA_TIMEOUT", "120"))


def call_ollama(model: str, prompt: str, temperature: float = 0.0) -> dict:
    """
    调用 Ollama /api/generate 端点

    参数:
        model: 模型名称，如 "qwen2.5:7b"
        prompt: 提示词文本
        temperature: 0=贪心解码(确定性), 1=随机

    返回:
        dict 包含: response, duration_ms, tokens_generated, tokens_per_sec, success, error

    知识点:
        - stream=false: 非流式输出，等待完整响应后返回
        - eval_count: Ollama 返回的生成 token 数
        - eval_duration: Ollama 返回的生成耗时（纳秒）
    """
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,  # 非流式：一次返回完整结果
        "options": {
            "temperature": temperature,  # 0 = 贪心解码，结果确定
        }
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
    )

    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = json.loads(resp.read())
        elapsed_ms = int((time.time() - start) * 1000)

        # Ollama 返回的字段:
        # - response: 生成的文本
        # - eval_count: 生成的 token 数
        # - eval_duration: 生成耗时（纳秒）
        eval_count = data.get("eval_count", 0)
        eval_duration_ns = data.get("eval_duration", 0)
        # Ollama 内部计算的 tokens/sec（更准确）
        ollama_tps = eval_count / (eval_duration_ns / 1e9) if eval_duration_ns > 0 else 0

        return {
            "response": data.get("response", ""),
            "duration_ms": elapsed_ms,
            "tokens_generated": eval_count,
            "tokens_per_sec": round(ollama_tps, 1) if ollama_tps > 0 else round(eval_count / (elapsed_ms / 1000), 1) if elapsed_ms > 0 else 0,
            "success": True,
            "error": None,
        }
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        return {"response": "", "duration_ms": 0, "tokens_generated": 0, "tokens_per_sec": 0, "success": False, "error": f"HTTP {e.code}: {body[:200]}"}
    except urllib.error.URLError as e:
        return {"response": "", "duration_ms": 0, "tokens_generated": 0, "tokens_per_sec": 0, "success": False, "error": f"连接失败: {e.reason}. 请确认 Ollama 已启动: {OLLAMA_URL}"}
    except Exception as e:
        return {"response": "", "duration_ms": 0, "tokens_generated": 0, "tokens_per_sec": 0, "success": False, "error": str(e)}


def load_prompts(prompts_dir: str) -> list:
    """
    加载 prompts/ 目录下所有 YAML 题库文件

    返回: 合并后的题目列表，每题附加 source_file 字段
    """
    all_prompts = []
    yaml_files = sorted(Path(prompts_dir).glob("*.yaml"))
    if not yaml_files:
        print(f"⚠️  在 {prompts_dir} 下未找到 YAML 题库文件")
        return all_prompts

    for yaml_file in yaml_files:
        with open(yaml_file, encoding="utf-8") as f:
            prompts = yaml.safe_load(f)
            if not prompts:
                continue
            for p in prompts:
                p["source_file"] = yaml_file.name
                all_prompts.append(p)
        print(f"  📂 {yaml_file.name}: {len(prompts)} 题")

    return all_prompts


def load_models(models_file: str) -> list:
    """读取模型列表文件，忽略注释行和空行"""
    models = []
    with open(models_file, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                models.append(line)
    return models


def run_tests(models: list, prompts: list, output_dir: str):
    """
    执行所有 模型×题目 组合，串行调用

    知识点:
        - 串行而非并行：本地 GPU 通常一次只能跑一个模型，并行无收益
        - 每个模型测完后立即保存结果，避免中途崩溃丢失全部数据
    """
    total = len(models) * len(prompts)
    count = 0
    total_start = time.time()

    for model in models:
        print(f"\n{'='*60}")
        print(f"🤖 开始测试模型: {model}")
        print(f"{'='*60}")

        results = []
        model_start = time.time()

        for prompt_data in prompts:
            count += 1
            test_id = prompt_data.get("id", "unknown")
            dimension = prompt_data.get("dimension", "?")
            difficulty = prompt_data.get("difficulty", "?")

            print(f"\n  [{count}/{total}] {test_id} | {dimension} | {difficulty}")
            print(f"  ⏳ 调用中... (timeout={TIMEOUT}s)")

            result = call_ollama(model, prompt_data["prompt"])

            # 附加元数据
            result["model"] = model
            result["test_id"] = test_id
            result["dimension"] = dimension
            result["difficulty"] = difficulty
            result["prompt"] = prompt_data["prompt"]
            result["expected_answer"] = prompt_data.get("expected_answer", "")
            result["scoring_points"] = prompt_data.get("scoring_points", [])
            result["source_file"] = prompt_data.get("source_file", "")
            result["timestamp"] = time.strftime("%Y-%m-%dT%H:%M:%S")

            if result["success"]:
                print(f"  ✅ {result['duration_ms']}ms | {result['tokens_generated']} tokens | {result['tokens_per_sec']} tok/s")
                # 打印响应预览（前 200 字符）
                preview = result["response"][:200].replace("\n", " ↩ ")
                print(f"  📝 预览: {preview}...")
            else:
                print(f"  ❌ 错误: {result['error']}")

            results.append(result)

        # 立即保存该模型的结果（防丢失）
        safe_model_name = model.replace(":", "_").replace("/", "_")
        output_file = os.path.join(output_dir, f"{safe_model_name}.json")
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        model_elapsed = time.time() - model_start
        print(f"\n  📁 结果已保存: {output_file}")
        print(f"  ⏱  本模型耗时: {model_elapsed:.1f}s")

    total_elapsed = time.time() - total_start
    print(f"\n{'='*60}")
    print(f"✅ 全部测试完成！总耗时: {total_elapsed:.1f}s")
    print(f"   共测试 {len(models)} 个模型 × {len(prompts)} 道题 = {total} 次调用")
    print(f"   结果目录: {output_dir}/")
    print(f"{'='*60}")


def main():
    global OLLAMA_URL

    parser = argparse.ArgumentParser(description="Ollama 模型能力批量测试")
    parser.add_argument("--models", default="models.txt", help="模型列表文件 (默认: models.txt)")
    parser.add_argument("--prompts", default="prompts", help="题库目录 (默认: prompts/)")
    parser.add_argument("--output", default="results", help="结果输出目录 (默认: results/)")
    parser.add_argument("--url", default=None, help=f"Ollama API 地址 (默认: {OLLAMA_URL})")
    args = parser.parse_args()

    # 覆盖 API 地址
    if args.url:
        OLLAMA_URL = args.url

    os.makedirs(args.output, exist_ok=True)

    print("=" * 60)
    print("🧪 Ollama 模型能力批量测试")
    print("=" * 60)
    print(f"  API 地址: {OLLAMA_URL}")
    print(f"  超时: {TIMEOUT}s")
    print(f"  模型文件: {args.models}")
    print(f"  题库目录: {args.prompts}")
    print(f"  输出目录: {args.output}")
    print("=" * 60)

    # 加载模型和题库
    models = load_models(args.models)
    if not models:
        print("❌ 没有找到要测试的模型（请检查 models.txt）")
        sys.exit(1)

    print(f"\n📋 模型列表 ({len(models)} 个):")
    for m in models:
        print(f"   - {m}")

    print(f"\n📚 加载题库:")
    prompts = load_prompts(args.prompts)
    if not prompts:
        print("❌ 没有找到题目")
        sys.exit(1)

    # 按维度统计
    from collections import Counter
    dim_counts = Counter(p.get("dimension", "?") for p in prompts)
    print(f"\n📊 题目统计 ({len(prompts)} 题):")
    for dim, cnt in dim_counts.items():
        print(f"   {dim}: {cnt} 题")

    print(f"\n🔢 总调用数: {len(models)} × {len(prompts)} = {len(models) * len(prompts)}")
    print("=" * 60)

    # 确认后执行
    try:
        input("按 Enter 开始测试（Ctrl+C 取消）...")
    except KeyboardInterrupt:
        print("\n已取消。")
        sys.exit(0)

    run_tests(models, prompts, args.output)


if __name__ == "__main__":
    main()