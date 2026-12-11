knowledge_base = [
    {
        "keyword": "连接失败",
        "answer": "请先检查服务器地址、网络连通性和客户端服务状态。"
    },
    {
        "keyword": "安装失败",
        "answer": "请检查系统兼容性、安装权限和安装日志。"
    },
    {
        "keyword": "告警",
        "answer": "请检查告警详情、触发规则和相关进程信息。"
    },
    {
    "keyword": "密码重置",
    "answer": "请联系系统管理员重置密码。"
    }
]

def search_knowledge(question):

    for item in knowledge_base:
        if item["keyword"] in question:
            result = item["answer"]
            return result
    result="未找到相关知识"
    return result