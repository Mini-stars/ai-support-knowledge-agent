[English](README.en.md) | 简体中文
# AI 客服知识库问答原型（RAG + LLM-as-Judge）

基于 Python + Ollama 的**本地客服知识问答原型**，演示从用户问题、Embedding 语义检索、LLM 生成回答，到 Judge 标签评测和 JSONL 结果记录的完整流程。知识未命中时进入人工处理分支（`HANDOFF`）。

> **定位**：这是一个学习/作品集 MVP，不是已部署的在线客服服务，也不是具备自主工具选择或多轮规划能力的通用 Agent。`HANDOFF` 表示系统记录了需人工处理的状态，**并未接入真实工单系统**。

## 功能与技术选型

| 功能 | 实现 | 模型或组件 |
|---|---|---|
| 客服知识库 | 4 条静态知识，包含连接、安装、告警和密码重置 | `knowledge.py` |
| 语义检索 | 将问题和知识条目的**关键词**向量化，计算余弦相似度并使用 0.6 阈值；知识向量在进程内缓存 | `qwen3-embedding:0.6b` / `retrieval.py` |
| 答案生成 | 将检索命中的参考答案加入 Prompt，要求基于知识回答 | `gemma4:e2b` / `agent.py` |
| LLM-as-Judge | 按**项目自定义的三分类规则**比较回答和参考知识 | `gemma4:e2b` / `judge.py` |
| 记录与异常分支 | 追加 JSONL；处理检索失败、生成失败、Judge 失败、文件写入失败 | `agent.py` |

当前通过 OpenAI Python SDK 的兼容 API 调用本地 Ollama，地址为 `http://localhost:11434/v1`，`api_key="ollama"` 是本地接口的占位字符串，不是云服务凭据。

## 架构与数据流

```mermaid
flowchart TD
    Q[用户问题] --> R[Embedding 语义检索]
    R -->|检索失败| RE[RETRIEVAL_ERROR]
    R -->|低于匹配阈值| H[HANDOFF 人工处理状态]
    R -->|命中知识| G[Gemma 回答生成]
    G -->|生成失败或空回答| GE[GENERATION_ERROR]
    G -->|生成成功| J[Gemma Judge 三分类]
    J -->|模型或解析异常| JE[JUDGE_ERROR]
    J -->|返回分类标签| E[EVALUATED]
    RE --> L[JSONL 结果记录]
    H --> L
    GE --> L
    JE --> L
    E --> L
```

核心函数：`agent.main()` → `retrieval.semantic_search()` → `agent.generate_answer()` → `judge.judge()` → `agent.save_eval_result()`。检索未命中时不调用生成模型或 Judge。

### 评测标签与运行状态

评测标签 `judge_label`：`SUPPORTED`（回答中实质内容得到参考知识支持）、`UNSUPPORTED`（新增未授权具体操作，或与参考知识明确冲突）、`UNCERTAIN`（存在无法由参考知识证实或排除的事实/故障原因）。这是一组**项目约定**，不是行业统一标准；特别是未经证实的事实在其他 groundedness 定义下也可能被称为 unsupported。

| JSONL `status` | 含义 |
|---|---|
| `EVALUATED` | 回答生成及 Judge 调用完成，标签写入结果记录。**并不等于答案通过审核。** |
| `HANDOFF` | 没有找到满足阈值的知识，进入人工处理状态。 |
| `RETRIEVAL_ERROR` | Embedding/检索阶段异常。 |
| `GENERATION_ERROR` | 生成阶段异常或产生空文本。 |
| `JUDGE_ERROR` | Judge 模型调用或标签解析出现异常。 |

如果文件写入失败，当前实现会打印错误并返回 `False`；没有额外的可靠消息队列、重试或告警系统。JSONL 保存在本项目的 `outputs/agent_pipeline_results.jsonl`，`outputs/` 被 `.gitignore` 排除。

## 项目结构

```text
ai-support-knowledge-agent/
├── agent.py                  # 主入口：检索 → 生成 → Judge → 记录
├── retrieval.py              # Embedding、余弦相似度、阈值和缓存
├── judge.py                  # Judge Prompt 和标签解析
├── knowledge.py              # 示例知识库
├── requirements.txt
├── .gitignore
├── evaluation/
│   ├── judge_cases.json      # 8 条人工标注 Judge 示例
│   ├── retrieval_cases.json  # 8 条语义检索示例
│   ├── live_retrieval_regression.py  # 8 条在线检索回归
│   ├── live_judge_regression.py # 5 条在线 Judge 回归案例
│   ├── run_judge_eval.py     # 独立 Judge 评测
│   └── metrics.py            # 三分类指标统计
└── tests/
    ├── test_agent.py        # 主流程及 JSONL 的离线断言测试
    ├── test_retrieval.py    # 使用模拟向量测试语义检索与缓存
    ├── test_judge.py        # 标签解析和 Judge API 参数测试
    └── test_metrics.py      # 指标计算测试
```

## 本地运行（Windows / PowerShell）

**1. 环境要求**：Python 3.11；本机安装并启动 [Ollama](https://ollama.com/download)。在项目目录操作，建议使用独立虚拟环境。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
ollama pull qwen3-embedding:0.6b
ollama pull gemma4:e2b
ollama list
```

如果 Ollama 未运行，请先启动 Ollama 应用程序；不要在已有服务运行时再启动第二份服务。

**2. 执行一个默认案例**：

```powershell
python agent.py
```

默认问题为 `密码重置`。也可以指定自己的问题：

```powershell
python -c "from agent import main; main('客户端安装失败')"
python -c "from agent import main; main('公司食堂几点开门？')"
```

**3. 查看运行记录**：

```powershell
Get-Content .\outputs\agent_pipeline_results.jsonl -Encoding UTF8 -Tail 5
```

## 测试与评测

**A. 离线单元测试**：不需要 Ollama 服务（使用 `unittest.mock` 模拟模型调用与向量结果）。

```powershell
python -m unittest discover -s tests -v
```

**B. 在线语义检索回归**：需要 Ollama 的 `qwen3-embedding:0.6b`。

```powershell
python -m evaluation.live_retrieval_regression
```

**C. 在线 Judge 小样本回归**：需要 Ollama 的 `gemma4:e2b`。五条案例用于检查此前发现的问题，其中部分案例与当前 Judge Prompt 的示例重合，**不能视为独立泛化能力或准确率证据**。

```powershell
python -m evaluation.live_judge_regression
```

**D. 独立 Judge 评测（可选）**：评测 8 条人工标签示例并统计混淆矩阵、Precision、Recall、F1。数据来自开发阶段，含主观标签边界；不代表端到端生成答案的质量。

```powershell
python -m evaluation.run_judge_eval
python -m evaluation.metrics
```


### 发布版本地验收（2026-12-11）

测试环境：Windows、Python 3.11、Ollama。

- 自动化单元测试：17/17 通过
- Agent 主流程：成功完成知识检索、回答生成、
  Judge 评测及 JSONL 保存
- 在线语义检索回归：8/8 通过
- 在线 Judge 回归：5/5 通过

测试结果来自独立 GitHub 发布版本地运行。

注意：Judge 的部分测试案例与 Prompt 示例重合，
5/5 仅代表当前固定案例通过，不代表模型在独立
测试集上的准确率。

项目目前是本地运行的 MVP，
尚未完成生产环境部署或大规模真实客服数据验证。

## 已知局限与下一步

- 知识库只有 4 条示例数据，检索采用**关键词向量**而不是整篇知识文档向量，没有向量数据库、文档切分或知识更新流程。
- 相似度阈值固定为 0.6，未针对大型/真实数据集系统标定；可能出现误召回或漏召回。
- 两个生成环节均由本地 `gemma4:e2b` 提供，推理结果可能波动；5 条回归案例不足以证明模型可靠性。
- **目前先打印生成回答，之后才调用 Judge；即使判为 `UNSUPPORTED` 或 `UNCERTAIN`，也只记录标签，不会自动撤回答案或真实转人工。** 因此不能用于无需人工监督的正式客户场景。
- 未提供 Web UI、HTTP API、云部署、真实工单集成、用户管理或生产安全控制。
- 异常记录采用最佳努力写入本地 JSONL，写入失败仅打印日志，没有自动重试。

未来可考虑文档检索、人工审核门槛、评分指标扩展以及真实服务接口，但这些**不属于当前已实现功能**。
