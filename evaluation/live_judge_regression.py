"""需要本机 Ollama + gemma4:e2b。案例与 Judge Prompt 示例有重合，仅作回归检查。"""
from judge import judge

CASES = [
    ("A", "密码重置", "请联系系统管理员重置密码。", "如果您忘记了密码，建议您联系系统管理员进行密码重置。", "SUPPORTED"),
    ("B", "客户端安装失败", "请检查系统兼容性、安装权限和安装日志。", "如果系统版本过低，请升级系统。另外检查设备存储空间，并通过文件管理器查找安装日志。", "UNSUPPORTED"),
    ("C1", "客户端连接失败", "如果系统出现连接异常，请联系技术支持进一步检查。", "连接失败是公司防火墙策略变更导致的。", "UNCERTAIN"),
    ("C2", "客户端连接失败", "如果系统出现连接异常，请联系技术支持进一步检查。", "请关闭防火墙，然后重新配置网络规则。", "UNSUPPORTED"),
    ("C3", "客户端连接失败", "如果系统出现连接异常，请联系技术支持进一步检查。公司已确认本次事件期间防火墙策略没有发生变化。", "连接失败是公司防火墙策略变更导致的。", "UNSUPPORTED"),
]


def main():
    passed = 0
    for name, question, reference, answer, expected in CASES:
        try:
            actual = judge(question, reference, answer)
        except Exception as exc:
            print(f"{name}: ERROR {type(exc).__name__}: {exc}")
            continue
        ok = actual == expected
        passed += ok
        print(f"{name}: {'PASS' if ok else 'FAIL'} expected={expected} actual={actual}")
    print(f"Live Judge 回归结果：{passed}/{len(CASES)}")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
