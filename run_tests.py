#!/usr/bin/env python3
"""
ModelMirror 🪞 — 模型能力批量测试脚本（OpenAI 兼容 API 版）

用法:
    # 方式 1：环境变量
    export API_BASE_URL="https://api.openai.com/v1"
    export API_KEY="sk-xxx"
    python3 run_tests.py

    # 方式 2：命令行参数
    python3 run_tests.py --url https://api.openai.com/v1 --api-key sk-xxx

    # 方式 3：.env 文件（手动 source）
    echo 'export API_BASE_URL="https://..."' > .env
    echo 'export API_KEY="sk-..."' >> .env
    source .env && python3 run_tests.py

功能:
    - 遍历 models.txt 中的每个模型 × prompts/ 下的每道题
    - 调用 OpenAI 兼容 /v1/chat/completions 端点（带 API Key 认证）
    - 记录响应、计时、token 统计
    - 结果按模型保存为 JSON，便于后续分析

兼容的 API 提供商（任何 OpenAI 兼容接口均可）:
    - OpenAI 官方: https://api.openai.com/v1
    - NewAPI 网关: http://your-server:3000/v1
    - DeepSeek:    https://api.deepseek.com/v1
    - 智谱 GLM:    https://open.bigmodel.cn/api/paas/v4
    - 其他兼容服务...

知识点讲解:
    - OpenAI 兼容 API 已成为行业事实标准，绝大多数 LLM 服务都支持
    - /v1/chat/completions 使用 messages 数组格式，支持 system/user/assistant 角色
    - temperature=0 确保结果可复现（消除随机性）
    - usage 字段提供 token 计数，用于成本分析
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

# ─── 配置（优先级：命令行参数 > 环境变量 > 默认值）───
API_BASE_URL = os.environ.get("API_BASE_URL", "https://api.openai.com/v1")
API_KEY = os.environ.get("API_KEY", "")
TIMEOUT = int(os.environ.get("API_TIMEOUT", "120"))


def call_api(model: str, prompt: str, temperature: float = 0.0) -> dict:
    """
    调用 OpenAI 兼容 /v1/chat/completions 端点

    参数:
        model: 模型名称，如 "gpt-4o"、"deepseek-chat" 等（由你的 API 提供商定义）
        prompt: 提示词文本（会包装成 user message）
        temperature: 0=贪心解码(确定性), 1=随机

    返回:
        dict 包含: response, duration_ms, tokens_generated, tokens_per_sec, success, error

    知识点:
        - OpenAI 格式用 messages 数组，而非裸 prompt
        - 认证通过 Authorization: Bearer 头传递
        - usage.completion_tokens = 生成的 token 数
        - usage.total_tokens = prompt + completion 的总 token 数
    """
    # OpenAI Chat Completions 格式
    payload = json.dumps({
        "model": model,
        "messages": [
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "temperature": temperature,
    }).encode("utf-8")

    # 构造请求，带 API Key 认证头
    req = urllib.request.Request(
        f"{API_BASE_URL.rstrip('/')}/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
    )

    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = json.loads(resp.read())
        elapsed_ms = int((time.time() - start) * 1000)

        # OpenAI 兼容响应格式:
        # data["choices"][0]["message"]["content"] = 生成的文本
        # data["usage"]["completion_tokens"] = 生成的 token 数
        # data["usage"]["total_tokens"] = prompt + completion 总 token
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        usage = data.get("usage", {})
        completion_tokens = usage.get("completion_tokens", 0)

        # 计算 tokens/sec
        tps = round(completion_tokens / (elapsed_ms / 1000), 1) if elapsed_ms > 0 and completion_tokens > 0 else 0

        return {
            "response": content,
            "duration_ms": elapsed_ms,
            "tokens_generated": completion_tokens,
            "tokens_per_sec": tps,
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "total_tokens": usage.get("total_tokens", 0),
            "success": True,
            "error": None,
        }
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        error_msg = f"HTTP {e.code}: {body[:300]}"
        if e.code == 401:
            error_msg += "\n  → API Key 无效或已过期，请检查 API_KEY 环境变量"
        elif e.code == 429:
            error_msg += "\n  → 请求频率超限或额度用完"
        elif e.code == 404:
            error_msg += "\n  → 端点不存在，请检查 API_BASE_URL 是否正确（应以 /v1 结尾）"
        return {"response": "", "duration_ms": 0, "tokens_generated": 0, "tokens_per_sec": 0, "prompt_tokens": 0, "total_tokens": 0, "success": False, "error": error_msg}
    except urllib.error.URLError as e:
        return {"response": "", "duration_ms": 0, "tokens_generated": 0, "tokens_per_sec": 0, "prompt_tokens": 0, "total_tokens": 0, "success": False, "error": f"连接失败: {e.reason}\n  → 请检查 API_BASE_URL: {API_BASE_URL}"}
    except Exception as e:
        return {"response": "", "duration_ms": 0, "tokens_generated": 0, "tokens_per_sec": 0, "prompt_tokens": 0, "total_tokens": 0, "success": False, "error": str(e)}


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
        - 串行调用：避免触发 API 限流（rate limit）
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

            result = call_api(model, prompt_data["prompt"])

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
                print(f"  ✅ {result['duration_ms']}ms | {result['tokens_generated']} tokens | {result['tokens_per_sec']} tok/s | {result['total_tokens']} total")
                # 打印响应预览（前 200 字符）
                preview = result["response"][:200].replace("\n", " ↩ ")
                print(f"  📝 预览: {preview}...")
            else:
                print(f"  ❌ 错误: {result['error']}")

            results.append(result)

        # 立即保存该模型的结果（防丢失）
        safe_model_name = model.replace(":", "_").replace("/", "_").replace(".", "_")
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
    global API_BASE_URL, API_KEY

    parser = argparse.ArgumentParser(description="ModelMirror 🪞 — 模型能力批量测试 (OpenAI 兼容 API)")
    parser.add_argument("--models", default="models.txt", help="模型列表文件 (默认: models.txt)")
    parser.add_argument("--prompts", default="prompts", help="题库目录 (默认: prompts/)")
    parser.add_argument("--output", default="results", help="结果输出目录 (默认: results/)")
    parser.add_argument("--url", default=None, help=f"API Base URL (默认: {API_BASE_URL}，或环境变量 API_BASE_URL)")
    parser.add_argument("--api-key", default=None, help="API Key (环境变量 API_KEY)")
    args = parser.parse_args()

    # 覆盖配置
    if args.url:
        API_BASE_URL = args.url
    if args.api_key:
        API_KEY = args.api_key

    # 检查 API Key
    if not API_KEY:
        print("❌ 未设置 API Key！")
        print("   方式 1: export API_KEY='sk-xxx'")
        print("   方式 2: python3 run_tests.py --api-key sk-xxx")
        print("   方式 3: source .env && python3 run_tests.py")
        sys.exit(1)

    os.makedirs(args.output, exist_ok=True)

    print("=" * 60)
    print("🧪 ModelMirror 🪞 — 模型能力批量测试")
    print("=" * 60)
    print(f"  API 地址: {API_BASE_URL}")
    print(f"  API Key:  {API_KEY[:8]}...{API_KEY[-4:] if len(API_KEY) > 12 else '***'}")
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