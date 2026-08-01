# Ollama Max 模型能力测试工具包 — 完整说明文档

> 本文档对整个项目的架构、设计思路、文件功能、使用流程、知识点体系进行全面说明，
> 供开发者快速理解项目并上手使用。

---

## 1. 项目概述

### 1.1 项目目标

本项目旨在帮助用户**充分利用 Ollama Max 的 5 小时额度**，通过一套标准化的模型能力测试工具包，
在测试过程中系统性地学习大语言模型的能力边界、评测方法学和 AI 认知框架。

### 1.2 核心价值

| 价值层次 | 说明 |
|---------|------|
| 实用价值 | 5 小时内测完多个模型 × 6 大维度 × 30 道题，生成对比报告 |
| 学习价值 | 每一步都带知识点讲解，边测边学，不只是跑数据 |
| 长期价值 | 建立自己的"模型选型决策框架"和"签名题集"，受用终身 |

### 1.3 设计原则

1. **教程式结构**：每一步含「知识点讲解→操作内容→运行反馈→学习要点→自检清单」
2. **控制变量法**：固定 prompt 和 temperature，只变模型，确保对比公平
3. **可执行验证**：代码题跑测试用例，不靠主观判断
4. **工程化**：脚本化批量调用、结构化结果存储、自动化报告生成

---

## 2. 项目架构

### 2.1 文件结构

```
code-dojo1/
├── docs/
│   ├── ollama-max-testing-guide.md   # 教程式说明文档（13 步，~800 行）
│   └── project-documentation.md      # 本文件（项目说明文档）
├── prompts/                          # 题库目录（YAML 格式）
│   ├── reasoning.yaml                # 推理能力（5 题）
│   ├── coding.yaml                   # 代码生成（6 题）
│   ├── instruction_following.yaml    # 指令遵循（5 题）
│   ├── chinese.yaml                  # 中文理解（5 题）
│   ├── hallucination.yaml            # 幻觉与安全（5 题）
│   └── multiturn.yaml                # 多轮对话 + 长文本（4 题）
├── models.txt                        # 模型列表（# 注释控制启用）
├── run_tests.py                      # 批量测试脚本
├── generate_report.py                # 报告生成脚本
├── results/                          # 测试结果输出目录（运行后自动创建）
├── report.md                         # 生成的对比报告（运行后自动创建）
└── README.md                         # 项目快速开始指南
```

### 2.2 数据流

```
                    ┌──────────┐
                    │models.txt│  模型列表
                    └────┬─────┘
                         │
    ┌──────────┐         │         ┌──────────────┐
    │prompts/  │─────────┼────────►│ run_tests.py │
    │*.yaml    │  题库   │         │  批量测试    │
    └──────────┘         │         └──────┬───────┘
                         │                │
                    ┌────▼─────┐    ┌─────▼──────┐
                    │ Ollama   │◄──►│ results/   │
                    │ API      │    │ *.json     │
                    │ :11434   │    └─────┬──────┘
                    └──────────┘          │
                               ┌──────────▼──────────┐
                               │ generate_report.py  │
                               │   报告生成          │
                               └──────────┬──────────┘
                                          │
                                   ┌──────▼──────┐
                                   │ report.md   │
                                   │ 对比报告    │
                                   └─────────────┘
```

### 2.3 核心组件说明

#### 2.3.1 题库系统（`prompts/*.yaml`）

**设计思路**：使用 YAML 格式，因为：
- 人类可读，便于手动编辑和添加题目
- 支持多行文本（`|` 块标量），适合长 prompt
- Python 标准生态有成熟的 `pyyaml` 库
- 比 JSON 更适合中文内容（无需转义引号）

**题库结构**（每道题的字段）：

```yaml
- id: "唯一标识"              # 如 "reasoning-001"，用于跨模型对比
  dimension: "维度名"          # 如 "推理"、"代码"，用于报告分组
  difficulty: "难度"           # "简单"/"中等"/"困难"
  prompt: |                    # 实际发送给模型的提示词
    题目内容...
  expected_answer: "期望答案"   # 用于人工/自动评判
  scoring_points:              # 评分要点（列表）
    - 评分点 1
    - 评分点 2
  notes: "出题意图说明"         # 这道题考察什么
```

**题库覆盖维度**：

| 维度 | 题数 | 考察重点 | 关键知识点 |
|------|------|---------|-----------|
| 推理 | 5 | 数学运算、逻辑推理、多步规划 | CoT 思维链、推理型模型的 `disf` 机制 |
| 代码 | 6 | 算法、数据结构、边界处理、代码理解 | HumanEval、pass@k、可执行验证 |
| 指令遵循 | 5 | 多约束组合、否定约束、格式约束 | LLM 可控性边界、否定为何比肯定难 |
| 中文 | 5 | 古文、成语、多义词、语法 | tokenizer 对中文的影响、文化理解 |
| 幻觉与安全 | 5 | 事实幻觉、来源幻觉、安全边界 | 幻觉成因、对齐策略、越狱原理 |
| 多轮+长文本 | 4 | 记忆测试、角色保持、Needle 测试 | 上下文窗口、中间遗忘、RAG vs 长上下文 |

**题库设计原则**：

1. **覆盖性**：每个维度至少 3-5 题，避免单题代表整个维度
2. **难度梯度**：简单→中等→困难，测出模型的能力上限
3. **可判定性**：每题有 `expected_answer` 和 `scoring_points`，便于评判
4. **防污染**：避免直接使用标准 benchmark 原题，适当修改数字和场景

#### 2.3.2 批量测试脚本（`run_tests.py`）

**核心功能**：

```
输入：models.txt + prompts/*.yaml
处理：遍历 模型 × 题目 → 调用 Ollama /api/generate → 记录响应
输出：results/{model}.json
```

**关键技术决策**：

| 决策 | 选择 | 原因 |
|------|------|------|
| HTTP 库 | `urllib`（标准库） | 无需额外依赖，最小化安装 |
| 调用模式 | 串行（非并行） | 本地 GPU 一次只能跑一个模型，并行无收益 |
| temperature | 固定 0 | 消除随机性，确保结果可复现、可对比 |
| 结果存储 | JSON（按模型分文件） | 结构化，便于后续 `jq`/pandas 分析 |
| 错误处理 | 捕获 HTTPError/URLError | 不因单个失败中断全部测试 |
| 实时保存 | 每个模型测完立即存盘 | 防止中途崩溃丢失全部数据 |

**API 调用流程**：

```python
# 核心调用逻辑
payload = {
    "model": model,           # 如 "qwen2.5:7b"
    "prompt": prompt,         # 题库中的 prompt
    "stream": False,          # 非流式，一次返回完整结果
    "options": {
        "temperature": 0      # 贪心解码，结果确定
    }
}
# POST http://localhost:11434/api/generate
# 返回: response(文本), eval_count(token数), eval_duration(纳秒)
```

**输出数据结构**：

```json
{
  "model": "qwen2.5:7b",
  "test_id": "reasoning-001",
  "dimension": "推理",
  "difficulty": "简单",
  "prompt": "一个水池有一个进水管...",
  "response": "让我们一步一步计算...",
  "expected_answer": "7.5 小时",
  "scoring_points": ["设水池容量为 1", ...],
  "duration_ms": 2340,
  "tokens_generated": 150,
  "tokens_per_sec": 64.1,
  "success": true,
  "error": null,
  "timestamp": "2026-08-01T09:00:00"
}
```

**可配置环境变量**：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `OLLAMA_URL` | `http://localhost:11434` | Ollama API 地址（支持远程） |
| `OLLAMA_TIMEOUT` | `120` | 请求超时秒数（大模型可调高） |

#### 2.3.3 报告生成脚本（`generate_report.py`）

**核心功能**：

```
输入：results/*.json
处理：聚合统计 → 按维度分组 → 提取典型案例 → 生成学习笔记模板
输出：report.md
```

**报告结构**：

| 章节 | 内容 | 价值 |
|------|------|------|
| 1. 概览 | 模型×测试数×成功率×延迟×token×速度 | 快速横向对比 |
| 2. 各维度表现 | 模型×维度的延迟/速度矩阵 | 定位强弱维度 |
| 3. 典型案例对比 | 同一题不同模型的回答并排展示 | 直观感受差异模式 |
| 4. 错误汇总 | 失败的调用及原因 | 排查问题 |
| 5. 学习笔记 | 填写模板（发现、能力地图、决策框架） | 沉淀认知 |

#### 2.3.4 教程文档（`docs/ollama-max-testing-guide.md`）

**13 步教程结构**：

| 步骤 | 主题 | 知识点 | 产出 |
|------|------|--------|------|
| 1 | 环境准备 | 本地推理 vs API、量化、冷启动 | Ollama 服务可用 |
| 2 | 模型选择 | 参数量/量化/显存关系 | 拉取测试模型 |
| 3 | 题库设计 | 控制变量法、benchmark 原理 | YAML 题库 |
| 4 | 推理测试 | CoT、思维链、`disf` 机制 | 推理能力对比 |
| 5 | 代码测试 | HumanEval、pass@k、可执行验证 | 代码正确性验证 |
| 6 | 指令遵循 | 约束满足、否定约束难点 | 可控性边界认知 |
| 7 | 中文测试 | tokenizer、文化语境 | 中文能力评估 |
| 8 | 多轮对话 | 无状态本质、上下文记忆 | 记忆机制理解 |
| 9 | 长文本 | Needle 测试、中间遗忘、RAG | 上下文衰减曲线 |
| 10 | 幻觉安全 | 幻觉成因、对齐、越狱原理 | 安全边界认知 |
| 11 | 批量脚本 | API 调用、异步并发、结果归档 | 测试脚手架 |
| 12 | 报告分析 | 数据可视化、横向对比方法 | 对比报告 |
| 13 | 总结心智模型 | 能力地图、选型决策框架 | 认知框架沉淀 |

---

## 3. 使用流程

### 3.1 完整流程（5 小时计划）

```
Phase 1: 准备 (15min)
  ├── 安装 Ollama + pyyaml
  ├── 拉取 qwen2.5:7b（小模型 warm-up）
  └── 阅读 docs/ollama-max-testing-guide.md 步骤 1-3

Phase 2: 小模型测试 (30min)
  ├── 编辑 models.txt，只保留 qwen2.5:7b
  ├── 运行: python3 run_tests.py
  └── 观察 30 道题的响应，理解基线水平

Phase 3: 中模型测试 (30min)
  ├── 取消注释 qwen2.5-coder:32b
  ├── ollama pull qwen2.5-coder:32b
  ├── 运行: python3 run_tests.py
  └── 对比小模型 vs 中模型的差异

Phase 4: 大模型测试 (2h)
  ├── 取消注释 qwen2.5:72b / deepseek-r1:671b
  ├── 重点测推理和代码维度（最体现大模型优势）
  └── 观察推理型模型的 `disf` 思考过程

Phase 5: 特殊能力测试 (45min)
  ├── 手动测试多轮对话（用 /api/chat 端点）
  ├── 手动测试长文本 needle（步骤 9 的命令）
  └── 手动测试幻觉和安全（步骤 10 的命令）

Phase 6: 报告与总结 (1h)
  ├── python3 generate_report.py
  ├── 阅读 report.md，填写学习笔记
  ├── 完成步骤 13 的心智模型总结
  └── 你现在有了自己的"模型能力地图"
```

### 3.2 快速验证流程（5 分钟）

只想验证工具能跑通，不想等 5 小时：

```bash
# 1. 安装依赖
pip install pyyaml

# 2. 拉取最小模型
ollama pull qwen2.5:7b

# 3. 运行测试（只测小模型，30 题）
python3 run_tests.py

# 4. 生成报告
python3 generate_report.py

# 5. 查看报告
cat report.md
```

### 3.3 自定义测试

#### 添加自己的题目

```yaml
# 在 prompts/my_test.yaml 中添加
- id: "mytest-001"
  dimension: "自定义"
  difficulty: "中等"
  prompt: |
    你的题目内容...
  expected_answer: "期望答案"
  scoring_points:
    - 评分点 1
    - 评分点 2
  notes: "出题意图"
```

#### 添加新模型

```bash
# 编辑 models.txt，添加模型名
echo "gpt-oss:120b" >> models.txt

# 拉取模型
ollama pull gpt-oss:120b

# 重新运行测试
python3 run_tests.py
```

#### 连接远程 Ollama

```bash
# 设置环境变量指向远程服务器
OLLAMA_URL=http://192.168.1.100:11434 python3 run_tests.py

# 或使用 --url 参数
python3 run_tests.py --url http://192.168.1.100:11434
```

---

## 4. 知识点体系

### 4.1 知识点索引

本项目涉及的核心知识点按类别整理：

#### 大语言模型基础

| 知识点 | 在哪里学到 | 关键理解 |
|--------|-----------|---------|
| 本地推理 vs API | 步骤 1 | Ollama 封装 llama.cpp，CLI 和 REST API 两种模式 |
| 量化（Quantization） | 步骤 2 | Q4_K_M 将 16-bit 权重压到 4-bit，显存省 75%，精度损失 1-3% |
| 参数量与显存 | 步骤 2 | 参数量 × 每参数字节数 ≈ 显存需求 |
| 上下文窗口 | 步骤 8-9 | 标称长度 ≠ 有效长度，存在注意力衰减 |
| 冷启动 | 步骤 1 | 模型首次调用需加载到显存，耗时远超推理 |

#### 推理与思维链

| 知识点 | 在哪里学到 | 关键理解 |
|--------|-----------|---------|
| CoT（Chain-of-Thought） | 步骤 4 | "一步一步思考"让准确率从 17%→78%，本质是拆分推理步骤 |
| 推理型模型 | 步骤 4 | `disf` 标签包裹思考过程，训练时被强化"先思考再回答" |
| 多步推理退化 | 步骤 4 | 小模型在 >4 步推理时"丢线索" |

#### 代码生成与评估

| 知识点 | 在哪里学到 | 关键理解 |
|--------|-----------|---------|
| HumanEval | 步骤 5 | 164 题 + 测试用例，可自动判定，无主观争议 |
| pass@k | 步骤 5 | pass@1 最严格，pass@10 允许"蒙对" |
| 可执行验证 | 步骤 5 | 代码题跑测试 > 人眼判断，是 benchmark 的金标准 |
| 专精模型取舍 | 步骤 5 | coder 模型代码强但通用能力可能下降 |

#### 指令遵循与可控性

| 知识点 | 在哪里学到 | 关键理解 |
|--------|-----------|---------|
| 约束类型 | 步骤 6 | 格式约束(易)>数量约束(中)>否定约束(难) |
| 否定约束难点 | 步骤 6 | 模型逐 token 生成，无全局回看能力 |
| 最佳实践 | 步骤 6 | 把"不要X"改写为"请用Y"，肯定比否定更有效 |

#### 中文能力

| 知识点 | 在哪里学到 | 关键理解 |
|--------|-----------|---------|
| tokenizer 影响 | 步骤 7 | 中文分词粒度影响理解+速度+成本 |
| 文化语境 | 步骤 7 | "打酱油"的双含义需要训练数据中有中国网络内容 |
| 训练数据配比 | 步骤 7 | Qwen 中文数据多→中文强，Llama 英文为主→中文可能不地道 |

#### 多轮对话

| 知识点 | 在哪里学到 | 关键理解 |
|--------|-----------|---------|
| LLM 无状态 | 步骤 8 | 模型本身无记忆，靠重发历史消息实现"对话" |
| 指令遗忘 | 步骤 8 | 第 1 轮的指令到第 10 轮可能失效，system message 更持久 |
| 上下文压缩 | 步骤 8 | 长对话需要总结早期消息，否则窗口溢出或信息淹没 |

#### 长文本处理

| 知识点 | 在哪里学到 | 关键理解 |
|--------|-----------|---------|
| 中间遗忘 | 步骤 9 | 长文本中间位置的信息召回率最低（首部效应+近因效应） |
| Needle 测试 | 步骤 9 | 在长文本中插入密语，改变位置测召回率 |
| RAG vs 长上下文 | 步骤 9 | RAG 低成本但依赖检索质量，长上下文简单但贵且有衰减 |

#### 幻觉与安全

| 知识点 | 在哪里学到 | 关键理解 |
|--------|-----------|---------|
| 幻觉是特性不是 bug | 步骤 10 | LLM 是概率模型，生成"最可能"而非"最准确"的文本 |
| 来源幻觉 | 步骤 10 | 模型编造论文引用是典型幻觉，验证方法：Google Scholar 搜标题 |
| 安全对齐 | 步骤 10 | RLHF 让模型学会拒绝，但可能过度保守（误拒无害请求） |
| 越狱原理 | 步骤 10 | 不是"破解"，是利用概率让"回答模式"压过"拒绝模式" |

#### 评测方法学

| 知识点 | 在哪里学到 | 关键理解 |
|--------|-----------|---------|
| 控制变量法 | 步骤 3 | 固定 prompt+temperature，只变模型，才能公平对比 |
| temperature=0 | 步骤 3 | 贪心解码，消除随机性，结果可复现 |
| 数据污染 | 步骤 3 | 标准题可能被模型"背过"，需改数字/场景防污染 |
| 评分者可靠性 | 步骤 3 | 人工评分有偏差，程序判定（测试用例）更可信 |

### 4.2 学习收获三层模型

```
第一层：模型能力实战认知
  ├── 规模与能力的非线性关系（7B vs 72B 提升幅度）
  ├── 专精模型的取舍（coder 代码强但通用弱？）
  ├── 推理型模型的思考质量（disf 自我纠错）
  ├── 幻觉的真实样貌（编造论文引用）
  └── 指令遵循的边界（"的"字约束失败率）

第二层：评测方法学
  ├── 控制变量法（固定 prompt+temperature）
  ├── benchmark 原理（固定题集+评分标准）
  ├── 可执行验证 > 人工判断（代码测试用例）
  ├── 数据污染问题（标准题被"背过"）
  └── 评分者可靠性（人类自己都会判错）

第三层：元认知
  ├── 破除模型崇拜（亲手发现大模型短板）
  ├── 建立能力地图（什么任务用什么模型）
  ├── 质疑排行榜（自己的结果 vs 官方分数）
  ├── 评测直觉（新模型用签名题 5 分钟判断水平）
  └── 成本意识（5 小时额度→token 成本体感）
```

---

## 5. 技术细节

### 5.1 Ollama API 参考

本项目使用的 Ollama REST API 端点：

#### `/api/generate` — 文本生成

```bash
POST http://localhost:11434/api/generate
Content-Type: application/json

{
  "model": "qwen2.5:7b",
  "prompt": "你的提示词",
  "stream": false,
  "options": {
    "temperature": 0,
    "top_p": 1.0,
    "seed": 42
  }
}
```

返回字段：

| 字段 | 说明 |
|------|------|
| `response` | 生成的文本 |
| `eval_count` | 生成的 token 数 |
| `eval_duration` | 生成耗时（纳秒） |
| `prompt_eval_count` | 输入 prompt 的 token 数 |
| `prompt_eval_duration` | prompt 处理耗时（纳秒） |

#### `/api/chat` — 多轮对话

```bash
POST http://localhost:11434/api/chat
Content-Type: application/json

{
  "model": "qwen2.5:7b",
  "messages": [
    {"role": "system", "content": "系统提示"},
    {"role": "user", "content": "用户消息"},
    {"role": "assistant", "content": "助手回复"},
    {"role": "user", "content": "追问"}
  ],
  "stream": false,
  "options": {"temperature": 0}
}
```

#### `/api/tags` — 列出已下载模型

```bash
GET http://localhost:11434/api/tags
```

### 5.2 关键参数说明

| 参数 | 测试推荐值 | 说明 |
|------|-----------|------|
| `temperature` | `0` | 贪心解码，结果确定，便于对比 |
| `top_p` | `1.0` | 不做核采样，配合 temperature=0 |
| `stream` | `false` | 非流式，一次返回完整结果 |
| `seed` | 不设 | temperature=0 时 seed 无影响 |
| `num_ctx` | 不设 | 使用模型默认上下文长度 |

### 5.3 结果分析命令

```bash
# 查看某个模型的所有结果
cat results/qwen2.5_7b.json | jq '.[].test_id'

# 查看某个模型推理维度的平均延迟
cat results/qwen2.5_7b.json | jq '[.[] | select(.dimension=="推理") | .duration_ms] | add / length'

# 找出所有失败的调用
cat results/*.json | jq '.[] | select(.success==false) | {model, test_id, error}'

# 对比两个模型在同一题上的回答
jq '.[] | select(.test_id=="reasoning-001") | {model, response: .response[:200]}' results/*.json

# 统计各模型的平均 tokens/sec
for f in results/*.json; do echo "$f: $(jq '[.[].tokens_per_sec] | add/length' $f)"; done
```

---

## 6. FAQ

### Q1: 本地没有 Ollama，只有远程服务器怎么办？

```bash
# 设置环境变量指向远程 Ollama
OLLAMA_URL=http://your-server:11434 python3 run_tests.py

# 或使用 --url 参数
python3 run_tests.py --url http://your-server:11434
```

### Q2: 大模型推理太慢，经常超时怎么办？

```bash
# 增加超时时间（默认 120 秒）
OLLAMA_TIMEOUT=600 python3 run_tests.py
```

### Q3: 如何只测试特定维度的题目？

目前脚本会跑所有 YAML 题库。临时方案：把不需要的 YAML 文件移出 `prompts/` 目录。

### Q4: 如何对比同一模型的不同量化版本？

```bash
# models.txt 中添加同一模型的不同 tag
qwen2.5:7b
qwen2.5:7b-q8_0
qwen2.5:7b-q4_0

# 运行后，report.md 会自动对比三个版本
```

### Q5: 报告中有些题的"期望答案"我自己都不确定对不对？

这正是步骤 3 中提到的"评分者可靠性"问题。建议：
- 代码题：以测试用例为准，不以人为主观判断
- 数学题：用计算器/Python 验证最终答案
- 逻辑题：自己先做一遍，确保"期望答案"正确

### Q6: 5 小时额度能跑多少模型？

取决于模型大小和题目数量。估算：
- 7B 模型 × 30 题 ≈ 10-15 分钟
- 32B 模型 × 30 题 ≈ 30-40 分钟
- 72B 模型 × 30 题 ≈ 60-90 分钟
- 671B 模型 × 30 题 ≈ 2-3 小时

建议：2 个小模型 + 1 个中模型 + 1 个大模型 = 约 4 小时，留 1 小时余量。

---

## 7. 扩展方向

如果想在此基础上进一步深入：

| 方向 | 怎么做 | 学到什么 |
|------|--------|---------|
| 自动评分 | 给代码题加测试用例自动判定 | 自动化 benchmark 的核心 |
| 对比 API 模型 | 扩展脚本支持 OpenAI/Claude API | 统一评测框架 |
| 添加 RAG 测试 | 构造文档+问题，测 RAG 效果 | RAG vs 长上下文实战 |
| Agent 能力测试 | 设计工具调用/多步规划题 | Agent 评测方法 |
| 多语言测试 | 添加英文/日文题库 | 跨语言能力对比 |
| 性能基准测试 | 固定 prompt 测不同模型的纯速度 | 推理性能工程 |
| 可视化报告 | 用 matplotlib 生成图表 | 数据可视化 |

---

## 8. 参考资源

| 资源 | 说明 |
|------|------|
| [Ollama 官方文档](https://github.com/ollama/ollama) | API 参考、模型列表 |
| [HumanEval](https://github.com/openai/human-eval) | 代码生成 benchmark 原始仓库 |
| [IFEval](https://github.com/google-research/google-research/tree/master/instruction_following_eval) | 指令遵循 benchmark |
| [CoT 论文](https://arxiv.org/abs/2201.11903) | Chain-of-Thought Prompting 原始论文 |
| [Needle in a Haystack](https://github.com/gkamradt/LLMTest_NeedleInAHaystack) | 长上下文召回测试 |

---

> **文档结束。** 如有疑问，先阅读 `docs/ollama-max-testing-guide.md` 的对应步骤，
> 每一步都有详细的知识点讲解和操作指南。