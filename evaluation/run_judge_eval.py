"""可选的 8 条人工标注 Judge 评测；与五条回归测试分开。需要本地 Ollama。"""
import json
from pathlib import Path
from judge import judge

BASE = Path(__file__).resolve().parent
OUT = BASE.parent / "outputs" / "judge_eval_results.json"


def main():
    with (BASE / "judge_cases.json").open(encoding="utf-8") as f:
        cases = json.load(f)
    results = []
    for case in cases:
        try:
            actual = judge(case["question"], case["reference"], case["answer"])
            status = "OK"
        except Exception as error:
            actual = None
            status = f"ERROR: {type(error).__name__}"
        results.append({"case": case["case"], "expected": case["expected"], "actual": actual, "status": status})
        print(f"{case['case']}: expected={case['expected']} actual={actual} {status}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    correct = sum(r["actual"] == r["expected"] for r in results)
    print(f"已完成 {len(results)} 条，匹配 {correct} 条；结果保存在 {OUT}")
    print("注意：人工标签属项目规则，样本量较小，结果不代表生产准确率。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
