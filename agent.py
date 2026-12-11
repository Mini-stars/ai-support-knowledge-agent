from retrieval import semantic_search
from openai import OpenAI
from judge import judge
import json
from pathlib import Path


client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)

def generate_answer(question, reference):

    prompt = f"你是一名技术支持助手，只能根据以下知识回答用户问题，不得添加参考知识中不存在的操作步骤或故障原因，若参考资料不足，应说明无法确认，并建议联系人工技术支持。\n参考知识:{reference}\n\n用户问题:{question}"

    response = client.chat.completions.create(
        model="gemma4:e2b",
        messages=[
            {
                "role": "user",
                "content":prompt
            }
        ],
        temperature=0
    )

    answer= response.choices[0].message.content
    return answer


RESULTS_PATH = Path(__file__).resolve().parent / "outputs" / "agent_pipeline_results.jsonl"


def save_eval_result(question, reference, answer, judge_label, status):

    eval_result = {
        "question": question,
        "reference": reference,
        "answer": answer,
        "judge_label": judge_label,
        "status": status
    }

    try:
        RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(RESULTS_PATH, "a", encoding="utf-8") as file:
            json.dump(eval_result, file, ensure_ascii=False)
            file.write("\n")

    except OSError as error:
        print("评测记录保存失败：", error)
        return False

    print("评测记录已追加保存")
    return True



def main(question):
    print(f"\n===== 当前测试问题：{question} =====")

    # 第一阶段：语义检索
    try:
        reference = semantic_search(question)

    except Exception as error:
        print("语义检索失败：", error)

        status = "RETRIEVAL_ERROR"
        save_eval_result(question, None, None, None, status)
        return

    # 第二阶段：判断知识是否命中
    if reference == "未找到相关知识":
        print("请联系人工解决问题")

        status = "HANDOFF"
        save_eval_result(question, reference, None, None, status)
        return

    # 第三阶段：生成客服回答
    print("===== AI 客服 Agent =====\n检索到参考知识")

    try:
        answer_result = generate_answer(question, reference)

        if not answer_result or not answer_result.strip():
            raise ValueError("LLM 返回空内容")

    except Exception as error:
        print("LLM 调用失败：", error)

        status = "GENERATION_ERROR"
        save_eval_result(question, reference, None, None, status)
        return

    print(f"===== 客服回答 =====\n{answer_result}")

    # 第四阶段：Judge 评测
    try:
        answer_label = judge(question, reference, answer_result)

    except Exception as error:
        print("Judge 评测失败：", error)

        status = "JUDGE_ERROR"
        save_eval_result(question, reference, answer_result, None, status)
        return

    # 第五阶段：保存正常评测结果
    status = "EVALUATED"

    save_eval_result(
        question,
        reference,
        answer_result,
        answer_label,
        status
    )

    print(f"===== Judge 评审 =====\n{answer_label}")
    print(f"===== 最终评测结果 =====\n{answer_label}")



if __name__ == "__main__":

    main("密码重置")
