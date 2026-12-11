from knowledge import knowledge_base
from openai import OpenAI

from math import sqrt

def cosine_similarity(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = sqrt(sum(x * x for x in a))
    norm_b = sqrt(sum(y * y for y in b))

    return dot / (norm_a * norm_b)

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)

knowledge_vector_cache = {}

def semantic_search(question):

    best_score = -1.0
    best_answer = None
    threshold = 0.6

    response = client.embeddings.create(
        model="qwen3-embedding:0.6b",
        input=question
    )

    question_vector = response.data[0].embedding

    for item in knowledge_base:
        knowledge = item["keyword"]
        if knowledge not in knowledge_vector_cache:

            response = client.embeddings.create(
                model="qwen3-embedding:0.6b",
                input=knowledge
            )
            knowledge_vector = response.data[0].embedding
            knowledge_vector_cache[knowledge]=knowledge_vector
            print("首次生成知识向量：", knowledge)

        score = cosine_similarity(question_vector,knowledge_vector_cache[knowledge])

        if score >= best_score:
            best_score = score
            best_answer = item["answer"]

    if best_score >= threshold:
        return best_answer
    else:
        return "未找到相关知识"


if __name__ == "__main__":
    print(semantic_search("如何修改密码？"))
    print(semantic_search("公司食堂几点开门？"))
