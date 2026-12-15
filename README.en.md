English | [简体中文](README.md)
# AI Support Knowledge Agent

A local technical-support question-answering prototype built with Python, Ollama, retrieval-augmented generation (RAG), and LLM-as-Judge. Inspired by enterprise support workflows, it demonstrates semantic retrieval, grounded answer generation, evaluation, and structured result logging.

This is a portfolio MVP, not a deployed customer service application. It follows a fixed RAG pipeline rather than autonomous tool selection or multi-step planning. The `HANDOFF` status indicates that human assistance is needed; no actual ticketing or handoff service is connected.

## Features and technology

| Component | Implementation |
| --- | --- |
| Knowledge base | Four static entries covering connectivity, installation, alerts, and password reset (`knowledge.py`) |
| Semantic retrieval | Embed user queries and knowledge-entry keywords, compute cosine similarity, apply a 0.6 threshold, and cache knowledge embeddings in memory (`retrieval.py`, `qwen3-embedding:0.6b`) |
| Answer generation | Include the retrieved reference answer in the prompt and instruct the model to answer from that knowledge (`agent.py`, `gemma4:e2b`) |
| LLM-as-Judge | Classify generated answers against reference knowledge using a project-specific three-class rubric (`judge.py`, `gemma4:e2b`) |
| Logging and error handling | Append JSONL results and handle retrieval, generation, evaluation, and file-write failures (`agent.py`) |

The OpenAI Python SDK connects to Ollama via its OpenAI-compatible endpoint at `http://localhost:11434/v1`. The value `api_key="ollama"` is a local placeholder, not a cloud API credential.

## Architecture and data flow

```mermaid
flowchart TD
    Q[User question] --> R[Embedding-based semantic retrieval]
    R -->|Retrieval failure| RE[RETRIEVAL_ERROR]
    R -->|Below threshold| H[HANDOFF: human assistance needed]
    R -->|Knowledge match| G[Gemma answer generation]
    G -->|Failure or empty answer| GE[GENERATION_ERROR]
    G -->|Successful generation| J[Gemma: three-class evaluation]
    J -->|Model or parsing error| JE[JUDGE_ERROR]
    J -->|Label returned| E[EVALUATED]
    RE --> L[JSONL result logging]
    H --> L
    GE --> L
    JE --> L
    E --> L
```

Main execution path: `agent.main()` → `retrieval.semantic_search()` → `agent.generate_answer()` → `judge.judge()` → `agent.save_eval_result()`.

If retrieval returns no qualifying match, neither the answer-generation model nor the judge is called.

### Evaluation labels and pipeline states

The `judge_label` field uses a project-specific rubric:

| Label | Meaning |
| --- | --- |
| `SUPPORTED` | Substantive claims in the answer are supported by the reference knowledge. |
| `UNSUPPORTED` | The answer introduces unauthorised specific actions or directly contradicts reference knowledge. |
| `UNCERTAIN` | The answer contains facts or potential causes that cannot be confirmed or ruled out using the reference. |

These categories are not an industry-wide standard. Other groundedness rubrics may classify unverified claims as unsupported.

| JSONL `status` | Meaning |
| --- | --- |
| `EVALUATED` | Generation and judge execution completed, and the label was recorded. This does not mean the answer passed evaluation. |
| `HANDOFF` | No knowledge entry met the retrieval threshold. |
| `RETRIEVAL_ERROR` | Embedding or retrieval failed. |
| `GENERATION_ERROR` | Generation failed or returned empty text. |
| `JUDGE_ERROR` | The judge request or label parsing failed. |

Results are appended to `outputs/agent_pipeline_results.jsonl`. The `outputs/` directory is excluded from Git. If writing fails, the program prints an error and returns `False`; there is no durable message queue, automatic retry, or alerting system.

## Project structure

```text
ai-support-knowledge-agent/
├── agent.py                        # Pipeline orchestration and logging
├── retrieval.py                    # Embeddings, similarity, threshold, cache
├── judge.py                        # Judge prompt and label parsing
├── knowledge.py                    # Sample knowledge base
├── requirements.txt
├── .gitignore
├── evaluation/
│   ├── judge_cases.json            # 8 manually labelled judge examples
│   ├── retrieval_cases.json        # 8 retrieval examples
│   ├── live_retrieval_regression.py # 8 live retrieval regression cases
│   ├── live_judge_regression.py     # 5 live judge regression cases
│   ├── run_judge_eval.py            # Standalone judge evaluation
│   └── metrics.py                   # Three-class evaluation metrics
└── tests/
    ├── test_agent.py               # Offline pipeline and JSONL tests
    ├── test_retrieval.py            # Mock embedding and cache tests
    ├── test_judge.py                # Label parsing and API argument tests
    └── test_metrics.py              # Metric calculation tests
```

## Getting started (Windows / PowerShell)

### 1. Set up the environment

Install Python 3.11 and [Ollama](https://ollama.com/download). Run the following commands from the repository directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
ollama pull qwen3-embedding:0.6b
ollama pull gemma4:e2b
ollama list
```

Start the Ollama application if the service is not already running. Do not start a second service instance when one is active.

### 2. Run the prototype

```powershell
python agent.py
```

The default question is `密码重置` (password reset). The current sample knowledge base and prompts are in Chinese, so the examples below retain the original Chinese input for reproducibility.

```powershell
python -c "from agent import main; main('客户端安装失败')"
python -c "from agent import main; main('公司食堂几点开门？')"
```

The first custom example concerns a client installation failure. The second asks about cafeteria opening hours, which is outside the sample support knowledge domain.

### 3. Inspect the result log

```powershell
Get-Content .\outputs\agent_pipeline_results.jsonl -Encoding UTF8 -Tail 5
```

## Testing and evaluation

### Offline unit tests

Ollama is not required: model requests and embeddings are mocked using `unittest.mock`.

```powershell
python -m unittest discover -s tests -v
```

### Live semantic retrieval regression

Requires the local `qwen3-embedding:0.6b` model.

```powershell
python -m evaluation.live_retrieval_regression
```

### Live judge regression

Requires `gemma4:e2b`. The five cases check previously identified issues; some overlap with examples in the judge prompt and are not an independent test of generalisation.

```powershell
python -m evaluation.live_judge_regression
```

### Standalone judge evaluation (optional)

Evaluate eight manually labelled development examples and calculate the confusion matrix, precision, recall, and F1-score. The label boundaries involve subjective judgement, and this evaluation does not measure end-to-end answer quality.

```powershell
python -m evaluation.run_judge_eval
python -m evaluation.metrics
```

### Recorded release validation (2026-12-11)

Environment: Windows, Python 3.11, Ollama.

| Check | Recorded result |
| --- | --- |
| Automated unit tests | 17/17 passed |
| Main pipeline | Retrieval, generation, judge evaluation, and JSONL logging completed |
| Live retrieval regression | 8/8 passed |
| Live judge regression | 5/5 passed |

These results were recorded during local validation of the GitHub release version. They describe the fixed test cases, not production reliability or general model accuracy. In particular, some judge cases overlap with prompt examples.

## Known limitations and future work

- The knowledge base contains only four sample entries. Retrieval embeds keywords, not full documents; there is no vector database, document chunking, or knowledge-update workflow.
- The fixed 0.6 threshold has not been systematically calibrated on a large real-world dataset and can produce false matches or missed matches.
- Generation and evaluation both use the local `gemma4:e2b` model, whose outputs may vary.
- The generated answer is printed **before** the judge runs. An `UNSUPPORTED` or `UNCERTAIN` label is logged, but does not retract the answer or initiate an actual human handoff. This prototype is not suitable for unsupervised production customer support.
- No web UI, HTTP API, cloud deployment, ticketing integration, user management, or production security controls are implemented.
- Local JSONL logging is best effort, with no automatic retry after write failures.

Potential next steps include document-level retrieval, a human-review gate, expanded evaluation, and a service API. These are future improvements, not current features.
