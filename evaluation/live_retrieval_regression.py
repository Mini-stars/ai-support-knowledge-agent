"""需要本地 Ollama + qwen3-embedding:0.6b 的 8 条检索回归案例。"""
import json
from pathlib import Path
from retrieval import semantic_search


def main():
    path = Path(__file__).resolve().parent / "retrieval_cases.json"
    with path.open(encoding="utf-8") as f:
        cases = json.load(f)
    passed = 0
    for i, case in enumerate(cases, start=1):
        try:
            actual = semantic_search(case["question"])
        except Exception as exc:
            print(f"检索案例 {i}: ERROR {type(exc).__name__}: {exc}")
            continue
        passed += actual == case["expected"]
        print(f"检索案例 {i}: {'PASS' if actual == case['expected'] else 'FAIL'} Q={case['question']!r}")
    print(f"检索回归结果：{passed}/{len(cases)}")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
