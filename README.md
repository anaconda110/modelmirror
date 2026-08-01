# ModelMirror 🪞 — 模型能力测试工具包

> **ModelMirror**：用模型当镜子，照清自己对 AI 的认知盲区。
>
> 边测边学——把"测模型"变成"照清自己对 AI 认知盲区"的过程。
> 得到的不是一份报告，而是一套"亲手验证"的思维方式。

## 📁 项目结构

```
modelmirror/
├── docs/
│   ├── ollama-max-testing-guide.md   # 教程式说明文档（13 步，每步带讲解+反馈+学习要点）
│   └── project-documentation.md      # 项目说明文档（架构、API 参考、知识点索引）
├── prompts/                          # 题库（YAML 格式）
│   ├── reasoning.yaml                # 推理能力（5 题）
│   ├── coding.yaml                   # 代码生成（6 题）
│   ├── instruction_following.yaml    # 指令遵循（5 题）
│   ├── chinese.yaml                  # 中文理解（5 题）
│   ├── hallucination.yaml            # 幻觉与安全（5 题）
│   └── multiturn.yaml                # 多轮对话 + 长文本（4 题）
├── models.txt                        # 模型列表（在此填写你要测试的模型名）
├── run_tests.py                      # 批量测试脚本（OpenAI 兼容 API）
├── generate_report.py                # 报告生成脚本
├── .gitignore
└── README.md                         # 本文件
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install pyyaml
```

### 2. 配置 API Key

脚本使用 **OpenAI 兼容 API**，支持任何兼容服务（OpenAI / DeepSeek / 智谱 / NewAPI 网关等）。

```bash
# 方式 1：环境变量（推荐）
export API_BASE_URL="https://api.openai.com/v1"   # 替换为你的 API 地址
export API_KEY="sk-xxx"                             # 替换为你的 API Key

# 方式 2：.env 文件
cat > .env << 'EOF'
export API_BASE_URL="https://api.openai.com/v1"
export API_KEY="sk-xxx"
EOF
source .env

# 方式 3：命令行参数
python3 run_tests.py --url https://api.openai.com/v1 --api-key sk-xxx
```

**常见 API 提供商地址**：

| 提供商 | API Base URL |
|--------|-------------|
| OpenAI 官方 | `https://api.openai.com/v1` |
| DeepSeek | `https://api.deepseek.com/v1` |
| 智谱 GLM | `https://open.bigmodel.cn/api/paas/v4` |
| Qwen / 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` |
| NewAPI 网关 | `http://your-server:3000/v1` |

### 3. 配置模型列表

编辑 `models.txt`，取消注释或添加你要测试的模型名（每行一个）：

```bash
# 例如（OpenAI）:
gpt-4o
gpt-4o-mini

# 例如（DeepSeek）:
deepseek-chat
deepseek-reasoner
```

### 4. 阅读教程（可选但推荐）

```bash
# 先读教程文档，了解每一步的知识点和操作
cat docs/ollama-max-testing-guide.md
```

### 5. 运行测试

```bash
# 运行批量测试（会提示按 Enter 确认）
python3 run_tests.py
```

### 6. 生成报告

```bash
# 从测试结果生成 Markdown 对比报告
python3 generate_report.py

# 查看报告
cat report.md
```

### 7. 填写学习笔记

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

## 🔧 常用命令

```bash
# 运行测试（默认读取 models.txt + prompts/ + 输出到 results/）
python3 run_tests.py

# 使用命令行参数指定 API
python3 run_tests.py --url https://api.deepseek.com/v1 --api-key sk-xxx

# 增加超时时间（大模型推理慢）
API_TIMEOUT=300 python3 run_tests.py

# 重新生成报告（不重跑测试）
python3 generate_report.py

# 查看某个模型的结果
cat results/gpt-4o.json | jq '.[0]'

# 搜索所有结果中包含关键词的回答
cat results/*.json | jq '.[] | select(.response | test("错误")) | {model, test_id, response}'
```

## 📖 学习收获

跑完这套测试，你将获得：

1. **模型能力实战认知**：不同模型的能力梯度、专精模型的取舍
2. **评测方法学**：控制变量法、benchmark 原理、可执行验证
3. **元认知**：破除模型崇拜、建立能力地图、质疑排行榜

详见 `docs/ollama-max-testing-guide.md` 步骤 13。