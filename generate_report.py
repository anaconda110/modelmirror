#!/usr/bin/env python3
"""
从 results/ 目录的 JSON 结果生成 Markdown 对比报告

用法:
    python3 generate_report.py --results results/ --output report.md

功能:
    - 汇总各模型的延迟、token、速度统计
    - 按维度分组对比
    - 展示典型案例（同一题不同模型回答对比）
    - 生成学习笔记模板

知识点讲解:
    - 报告是测试的"产出物"——没有报告的测试等于没测
    - 数据表格 > 文字描述：信息密度高，易于横向对比
    - 典型案例对比比平均分更有启发性——能看到"差异模式"
"""

import json
import os
import sys
import argparse
from pathlib import Path
from collections import defaultdict
from datetime import datetime


def load_results(results_dir: str) -> dict:
    """
    加载所有结果文件，按 model 组织

    返回: {model_name: [result1, result2, ...]}
    """
    all_results = {}
    json_files = sorted(Path(results_dir).glob("*.json"))

    if not json_files:
        print(f"❌ 在 {results_dir} 下未找到结果文件")
        return all_results

    for json_file in json_files:
        with open(json_file, encoding="utf-8") as f:
            data = json.load(f)
            for entry in data:
                model = entry.get("model", json_file.stem)
                if model not in all_results:
                    all_results[model] = []
                all_results[model].append(entry)

    return all_results


def compute_stats(results: list) -> dict:
    """计算一个模型结果的统计信息"""
    total = len(results)
    if total == 0:
        return {"total": 0, "success_count": 0, "success_rate": "N/A", "avg_duration_ms": 0, "avg_tokens": 0, "avg_tokens_per_sec": 0}

    success = sum(1 for r in results if r.get("success"))
    durations = [r.get("duration_ms", 0) for r in results if r.get("success")]
    tokens = [r.get("tokens_generated", 0) for r in results if r.get("success")]
    speeds = [r.get("tokens_per_sec", 0) for r in results if r.get("success") and r.get("tokens_per_sec", 0) > 0]

    return {
        "total": total,
        "success_count": success,
        "success_rate": f"{success/total*100:.0f}%",
        "avg_duration_ms": int(sum(durations) / len(durations)) if durations else 0,
        "avg_tokens": int(sum(tokens) / len(tokens)) if tokens else 0,
        "avg_tokens_per_sec": round(sum(speeds) / len(speeds), 1) if speeds else 0,
    }


def generate_markdown(all_results: dict, output_file: str):
    """生成 Markdown 对比报告"""
    lines = []
    lines.append("# Ollama 模型能力测试报告\n")
    lines.append(f"> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"> 模型数: {len(all_results)} | 题目数: {len(list(all_results.values())[0]) if all_results else 0}\n")

    # ─── 1. 概览表 ───
    lines.append("## 1. 📊 概览\n")
    lines.append("| 模型 | 测试数 | 成功率 | 平均延迟 | 平均token | 平均速度(tok/s) |")
    lines.append("|------|--------|--------|---------|---------|----------------|")
    for model, results in all_results.items():
        stats = compute_stats(results)
        lines.append(
            f"| {model} | {stats['total']} | {stats['success_rate']} | "
            f"{stats['avg_duration_ms']}ms | {stats['avg_tokens']} | {stats['avg_tokens_per_sec']} |"
        )
    lines.append("")

    # ─── 2. 各维度表现 ───
    lines.append("## 2. 📋 各维度表现\n")
    all_dims = set()
    for results in all_results.values():
        for r in results:
            all_dims.add(r.get("dimension", "未知"))
    all_dims = sorted(all_dims)

    lines.append("| 模型 | " + " | ".join(all_dims) + " |")
    lines.append("|------|" + "|".join(["---"] * len(all_dims)) + "|")
    for model, results in all_results.items():
        row = [model]
        for dim in all_dims:
            dim_results = [r for r in results if r.get("dimension") == dim]
            if dim_results:
                avg_dur = sum(r.get("duration_ms", 0) for r in dim_results) / len(dim_results)
                avg_tps = sum(r.get("tokens_per_sec", 0) for r in dim_results if r.get("tokens_per_sec", 0) > 0) / max(1, sum(1 for r in dim_results if r.get("tokens_per_sec", 0) > 0))
                row.append(f"{int(avg_dur)}ms / {avg_tps:.0f}tps ({len(dim_results)}题)")
            else:
                row.append("—")
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")

    # ─── 3. 典型案例对比 ───
    lines.append("## 3. 🔍 典型案例对比\n")
    lines.append("> 同一道题，不同模型的回答放在一起对比，最能看出差异。\n")

    if all_results:
        first_model_results = list(all_results.values())[0]
        # 选取前 5 道题作为典型案例
        for r in first_model_results[:5]:
            test_id = r.get("test_id", "")
            dimension = r.get("dimension", "")
            difficulty = r.get("difficulty", "")
            prompt_preview = r.get("prompt", "")[:120].replace("\n", " ")
            expected = r.get("expected_answer", "")

            lines.append(f"### {test_id} [{dimension}/{difficulty}]")
            lines.append(f"**题目**: {prompt_preview}...")
            lines.append(f"**期望答案**: {expected}\n")

            for model, results in all_results.items():
                match = next((x for x in results if x.get("test_id") == test_id), None)
                if match:
                    dur = match.get("duration_ms", 0)
                    tokens = match.get("tokens_generated", 0)
                    tps = match.get("tokens_per_sec", 0)
                    success = match.get("success", False)
                    response = match.get("response", "N/A")

                    status = "✅" if success else "❌"
                    lines.append(f"**{model}** {status} ({dur}ms, {tokens} tokens, {tps} tps):")
                    if success and response:
                        # 截取前 500 字符展示
                        lines.append(f"```")
                        lines.append(response[:500])
                        if len(response) > 500:
                            lines.append("... (截断)")
                        lines.append(f"```\n")
                    elif not success:
                        lines.append(f"```\n错误: {match.get('error', 'N/A')}\n```\n")
            lines.append("---\n")

    # ─── 4. 错误汇总 ───
    errors = []
    for model, results in all_results.items():
        for r in results:
            if not r.get("success"):
                errors.append(f"- **{model}** | {r.get('test_id', '?')}: {r.get('error', '?')}")

    if errors:
        lines.append("## 4. ⚠️ 错误汇总\n")
        lines.extend(errors)
        lines.append("")
    else:
        lines.append("## 4. ⚠️ 错误汇总\n")
        lines.append("✅ 无错误，所有调用均成功。\n")

    # ─── 5. 学习笔记模板 ───
    lines.append("## 5. 📝 学习笔记\n")
    lines.append("### 我的发现\n")
    lines.append("（填写你从测试中观察到的现象和思考）\n")
    lines.append("- [ ] 最大的惊喜是什么？")
    lines.append("- [ ] 最大的失望是什么？")
    lines.append("- [ ] 哪个模型性价比最高？")
    lines.append("- [ ] 哪个维度模型普遍弱？")
    lines.append("- [ ] 速度 vs 质量的权衡，我的选择是？\n")

    lines.append("### 模型能力地图\n")
    lines.append('（填完这张表，你就有自己的"模型选型速查卡"）\n')
    lines.append("| 维度 | 最强模型 | 原因 |")
    lines.append("|------|---------|------|")
    lines.append("| 推理 | | |")
    lines.append("| 代码 | | |")
    lines.append("| 中文 | | |")
    lines.append("| 指令遵循 | | |")
    lines.append("| 速度 | | |")
    lines.append("| 性价比 | | |\n")

    lines.append("### 选型决策框架\n")
    lines.append("```")
    lines.append("如果任务需要推理  → 我选 ___, 因为 ___")
    lines.append("如果任务需要代码  → 我选 ___, 因为 ___")
    lines.append("如果预算有限      → 我选 ___, 因为 ___")
    lines.append("如果需要长文本    → 我选 ___, 因为 ___")
    lines.append("```\n")

    # 写入文件
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"✅ 报告已生成: {output_file}")


def main():
    parser = argparse.ArgumentParser(description="生成模型能力测试对比报告")
    parser.add_argument("--results", default="results", help="结果目录 (默认: results/)")
    parser.add_argument("--output", default="report.md", help="输出报告文件 (默认: report.md)")
    args = parser.parse_args()

    all_results = load_results(args.results)
    if not all_results:
        print("❌ 没有找到结果文件，请先运行 run_tests.py")
        sys.exit(1)

    print(f"📊 加载结果: {len(all_results)} 个模型")
    for model, results in all_results.items():
        stats = compute_stats(results)
        print(f"   {model}: {stats['total']} 题, 成功率 {stats['success_rate']}")

    generate_markdown(all_results, args.output)


if __name__ == "__main__":
    main()