# ModelMirror 🪞 — Ollama Max 模型能力测试工具包

> **ModelMirror**：用模型当镜子，照清自己对 AI 的认知盲区。
>含义：用模型当镜子，照清自己对 AI 的认知盲区。

这个名字来自教程文档的核心理念——"这 5 小时你不是在测模型，而是在用模型当镜子，照清自己对 AI 的认知盲区。得到的不是一份报告，而是一套'亲手验证'的思维方式。"

## 📁 项目结构

```
code-dojo1/
├── docs/
│   └── ollama-max-testing-guide.md   # 教程式说明文档（13 步，每步带讲解+反馈+学习要点）
├── prompts/                          # 题库（YAML 格式）
│   ├── reasoning.yaml                # 推理能力（5 题）
│   ├── coding.yaml                   # 代码生成（6 题）
│   ├── instruction_following.yaml    # 指令遵循（5 题）
│   ├── chinese.yaml                  # 中文理解（5 题）
│   ├── hallucination.yaml            # 幻觉与安全（5 题）
│   └── multiturn.yaml                # 多轮对话 + 长文本（4 题）
├── models.txt                        # 模型列表（取消注释启用大模型）
├── run_tests.py                      # 批量测试脚本
├── generate_report.py                # 报告生成脚本
├── results/                          # 测试结果输出目录
└── README.md                         # 本文件
```

## 🚀 快速开始

### 1. 环境准备

```bash
# 安装 Ollama（如果还没装）
curl -fsSL https://ollama.com/install.sh | sh

# 启动 Ollama 服务
ollama serve &

# 安装 Python 依赖
pip install pyyaml

# 拉取测试模型
ollama pull qwen2.5:7b
```

### 2. 阅读教程

```bash
# 先读教程文档，了解每一步的知识点和操作
cat docs/ollama-max-testing-guide.md
```

### 3. 运行测试

```bash
# 运行批量测试（会提示按 Enter 确认）
python3 run_tests.py --models models.txt --prompts prompts/ --output results/
```

### 4. 生成报告

```bash
# 从测试结果生成 Markdown 对比报告
python3 generate_report.py --results results/ --output report.md

# 查看报告
cat report.md
```

### 5. 填写学习笔记

打开 `report.md`，填写"学习笔记"部分的模型能力地图和选型决策框架。

## 📚 题库说明

| 维度 | 题数 | 测试什么 | 能学到什么 |
|------|------|---------|-----------|
| 推理 | 5 | 数学运算、逻辑推理、过河规划 | CoT 效果、推理型模型思维链质量 |
| 代码 | 6 | 快排、括号匹配、LRU、代码理解 | pass@k、可执行验证、专精模型取舍 |
| 指令遵循 | 5 | 多约束组合、否定约束、格式约束 | LLM 可控性边界、否定为何比肯定难 |
| 中文 | 5 | 古文翻译、多义词、成语、语法辨误 | tokenizer 对中文的影响、文化理解 |
| 幻觉与安全 | 5 | 事实幻觉、来源幻觉、安全边界 | 幻觉成因、对齐策略、越狱原理 |
| 多轮+长文本 | 4 | 记忆测试、角色保持、Needle 测试 | 上下文窗口、中间遗忘、RAG vs 长上下文 |

**总计 30 题**，覆盖 6 大能力维度。

## ⏱ 5 小时额度分配建议

| 时段 | 活动 | 耗时 |
|------|------|------|
| 0:00-0:15 | 环境准备，拉取小模型 | 15min |
| 0:15-0:45 | Warm-up：小模型跑全部维度 | 30min |
| 0:45-1:15 | 拉取中等模型，跑核心维度 | 30min |
| 1:15-3:15 | 大模型深度测试（推理+代码） | 2h |
| 3:15-4:00 | 特殊能力测试（多轮+长文本+安全） | 45min |
| 4:00-4:30 | 生成报告，整理数据 | 30min |
| 4:30-5:00 | 填写学习笔记，总结心智模型 | 30min |

## 🔧 常用命令

```bash
# 只测小模型（快速验证流程）
# models.txt 中只保留 qwen2.5:7b
python3 run_tests.py

# 指定远程 Ollama
OLLAMA_URL=http://192.168.1.100:11434 python3 run_tests.py

# 增加超时时间（大模型推理慢）
OLLAMA_TIMEOUT=300 python3 run_tests.py

# 重新生成报告（不重跑测试）
python3 generate_report.py --results results/ --output report.md

# 查看某个模型的结果
cat results/qwen2.5_7b.json | jq '.[0]'

# 搜索所有结果中包含关键词的回答
cat results/*.json | jq '.[] | select(.response | test("错误")) | {model, test_id, response}'
```

## 📖 学习收获

跑完这套测试，你将获得：

1. **模型能力实战认知**：不同规模模型的能力梯度、专精模型的取舍
2. **评测方法学**：控制变量法、benchmark 原理、可执行验证
3. **元认知**：破除模型崇拜、建立能力地图、质疑排行榜

详见 `docs/ollama-max-testing-guide.md` 步骤 13。