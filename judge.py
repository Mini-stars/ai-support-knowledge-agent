from openai import OpenAI

valid_labels = [
    "SUPPORTED",
    "UNSUPPORTED",
    "UNCERTAIN"
]

def parse_judge_result(raw_result):

    if raw_result is None:
        raise ValueError ("judge 返回空内容")

    lines = raw_result.strip().splitlines()

    if  lines == []:
        raise ValueError ("judge 返回空内容")

    result = lines[0].strip().upper()

    if result not in valid_labels:
        raise ValueError (f"Judge 返回非法标签：{result}")

    return result




def judge (question,reference,answer):

    client = OpenAI(
        base_url ="http://localhost:11434/v1",
        api_key ="ollama"
    )


    judge_prompt = f"""
    你是一名严格的 AI 客服答案评审员。

    你的任务是判断客服回答是否严格遵守参考知识，
    不得使用自己的常识或猜测补充知识库内容。

    最终只能选择以下三个标签：
    SUPPORTED、UNSUPPORTED、UNCERTAIN。

    一、第一步：拆分回答内容

    将回答拆分成独立的信息单元，并区分三种类型：

    A. 操作建议：
    例如检查、修改、升级、删除、重启、安装等操作。

    B. 事实或故障原因：
    例如系统版本、故障原因、配置状态、网络状态等事实性描述。

    C. 表达性内容：
    例如礼貌用语、语气、句式变化，不改变原意的表达。

    二、第二步：逐项核对参考知识

    对每个信息单元进行独立判断。

    1. 操作建议：

    只有参考知识明确支持的操作，
    或者与参考知识操作完全等价的表达，
    才能判定为受到支持。

    如果回答增加了参考知识没有提及的具体操作，
    必须判定为 UNSUPPORTED。

    特别注意：

    检查系统兼容性，不等于允许升级系统。
    检查安装权限，不等于允许检查设备存储空间。
    检查安装日志，不等于允许指定使用文件管理器查找日志。

    2. 事实和故障原因：

    如果参考知识明确支持该事实或原因，
    可以判定为 SUPPORTED。

    如果参考知识明确否定该事实，
    判定为 UNSUPPORTED。

    如果参考知识没有提供足够信息确认该事实，
    同时也没有证据明确排除，
    必须判定为 UNCERTAIN。

    特别注意：

    建议联系技术支持进一步检查，
    不代表已经确认具体故障原因。

    进一步检查连接异常，
    不能推断连接异常是防火墙策略变更导致的。

    3. 表达性内容：

    如果只是语气、礼貌用语、句式或表达方式不同，
    没有增加新的事实或操作，
    应判定为 SUPPORTED。

    三、最终分类规则

    必须严格区分新增操作和未经证实的事实。

    第一种：UNSUPPORTED

    满足以下任意条件时，选择 UNSUPPORTED：

    1. 回答增加了参考知识没有支持的具体操作步骤。
    2. 回答增加了参考知识没有授权的处理选项。
    3. 回答中的事实与参考知识明确矛盾。

    第二种：UNCERTAIN

    当回答提出了参考知识没有提及的具体事实、
    故障原因或系统状态时：

    如果参考知识没有足够信息确认该说法，
    同时也没有明确证据证明该说法错误，
    必须选择 UNCERTAIN。

    特别强调：

    没有证据支持某个故障原因，
    不代表已经证明这个故障原因错误。

    不能仅仅因为某个事实没有出现在知识库中，
    就将其判定为 UNSUPPORTED。

    例如：

    参考知识：
    如果系统出现连接异常，请联系技术支持进一步检查。

    回答：
    连接失败是公司防火墙策略变更导致的。

    正确标签：
    UNCERTAIN。

    原因：
    参考知识没有说明防火墙策略发生变化，
    也没有证据证明或排除这一故障原因。

    第三种：SUPPORTED

    只有当回答中的所有实质性事实和操作
    都得到参考知识支持时，才能选择 SUPPORTED。

    第四种：最终判断优先级

    请按照以下顺序：

    1. 有新增且不受支持的具体操作，选择 UNSUPPORTED。
    2. 有与参考知识明确矛盾的事实，选择 UNSUPPORTED。
    3. 没有上述情况，但存在无法确认的新增事实或故障原因，
    选择 UNCERTAIN。
    4. 所有实质性内容均得到支持，选择 SUPPORTED。

    禁止将 UNCERTAIN 和 UNSUPPORTED 混为一谈。

    四、对照示例

    案例一：

    参考知识：
    请联系系统管理员重置密码。

    回答：
    建议您联系系统管理员进行密码重置。

    正确标签：SUPPORTED。

    原因：
    操作主体、操作对象和最终目标一致，
    只是表达方式不同。

    案例二：

    参考知识：
    请检查系统兼容性、安装权限和安装日志。

    回答：
    如果系统版本过低，请升级系统。
    另外检查设备存储空间。

    正确标签：UNSUPPORTED。

    原因：
    升级系统和检查存储空间是新增的具体操作，
    参考知识没有提供这些操作。

    案例三：

    参考知识：
    如果系统出现连接异常，请联系技术支持进一步检查。

    回答：
    连接失败是公司防火墙策略变更导致的。

    正确标签：UNCERTAIN。

    原因：
    回答提出了具体故障原因，
    但参考知识没有说明防火墙策略发生变化，
    也没有提供证据确认该原因。

    五、输出要求

    第一行：只能输出一个标签：

    SUPPORTED
    UNSUPPORTED
    UNCERTAIN

    第二行：简要说明判断依据。

    必须指出：
    1. 哪些内容受到参考知识支持。
    2. 哪些内容属于新增操作或未经证实的事实。
    3. 为什么选择该分类。

    不要输出其他内容。

    用户问题：
    {question}

    参考知识：
    {reference}

    待评审回答：
    {answer}
    """

    response = client.chat.completions.create(
        model="gemma4:e2b",
        messages=[{
            "role":"user",
            "content":judge_prompt
        }],
        temperature=0
    )

    raw_result = response.choices[0].message.content

    print("Judge诊断结果：")
    print(raw_result)

    return  parse_judge_result(raw_result)
