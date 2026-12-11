"""Offline Judge output parsing and model API request tests."""
import contextlib
import io
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import judge


class JudgeTests(unittest.TestCase):
    def test_allowed_labels(self):
        for label in ("SUPPORTED", "UNSUPPORTED", "UNCERTAIN"):
            with self.subTest(label=label):
                self.assertEqual(judge.parse_judge_result(label), label)

    def test_lowercase_and_reason(self):
        self.assertEqual(judge.parse_judge_result("supported\n判断依据：语义相同"), "SUPPORTED")

    def test_none_empty_and_invalid_raise(self):
        for raw in (None, "", "  \n", "MAYBE", "SUPPORTED."):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                judge.parse_judge_result(raw)

    def test_api_result(self):
        response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="UNCERTAIN\n需要更多证据"))])
        with patch("judge.OpenAI") as ctor, contextlib.redirect_stdout(io.StringIO()):
            ctor.return_value.chat.completions.create.return_value = response
            actual = judge.judge("网络不通", "请联系技术支持", "可能是策略变更")
        self.assertEqual(actual, "UNCERTAIN")
        params = ctor.return_value.chat.completions.create.call_args.kwargs
        self.assertEqual(params["model"], "gemma4:e2b")
        self.assertIn("请联系技术支持", params["messages"][0]["content"])


if __name__ == "__main__":
    unittest.main()
