"""根据单独的 Judge 人工标签评测结果计算三分类 Precision/Recall/F1。"""
import json
from pathlib import Path

LABELS = ("SUPPORTED", "UNSUPPORTED", "UNCERTAIN")
RESULTS = Path(__file__).resolve().parent.parent / "outputs" / "judge_eval_results.json"


def compute_metrics(records):
    matrix = {expected: {actual: 0 for actual in LABELS} for expected in LABELS}
    invalid = 0
    for item in records:
        expected, actual = item.get("expected"), item.get("actual")
        if expected not in LABELS or actual not in LABELS:
            invalid += 1
            continue
        matrix[expected][actual] += 1
    scores = {}
    for label in LABELS:
        tp = matrix[label][label]
        predicted = sum(matrix[expected][label] for expected in LABELS)
        actual = sum(matrix[label][guess] for guess in LABELS)
        precision = tp / predicted if predicted else 0.0
        recall = tp / actual if actual else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        scores[label] = {"precision": precision, "recall": recall, "f1": f1}
    valid = sum(sum(row.values()) for row in matrix.values())
    return matrix, scores, valid, invalid


def main():
    with RESULTS.open(encoding="utf-8") as f:
        records = json.load(f)
    matrix, scores, valid, invalid = compute_metrics(records)
    print("混淆矩阵（行=预期，列=模型）：", matrix)
    for label, score in scores.items():
        print(label, " ".join(f"{name}={value:.1%}" for name, value in score.items()))
    print(f"有效记录：{valid}，无效/失败记录：{invalid}")


if __name__ == "__main__":
    main()
