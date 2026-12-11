"""Offline unit tests. Mock LLM calls; no local Ollama service required."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import agent


class AgentFlowTests(unittest.TestCase):
    def invoke(self, question="测试问题"):
        with contextlib.redirect_stdout(io.StringIO()):
            agent.main(question)

    def test_evaluated_path(self):
        with patch("agent.semantic_search", return_value="参考知识"), \
             patch("agent.generate_answer", return_value="模型回答") as generate, \
             patch("agent.judge", return_value="SUPPORTED") as judge, \
             patch("agent.save_eval_result") as save:
            self.invoke()
        generate.assert_called_once_with("测试问题", "参考知识")
        judge.assert_called_once_with("测试问题", "参考知识", "模型回答")
        save.assert_called_once_with("测试问题", "参考知识", "模型回答", "SUPPORTED", "EVALUATED")

    def test_handoff_skips_generation_and_judge(self):
        with patch("agent.semantic_search", return_value="未找到相关知识"), \
             patch("agent.generate_answer") as generate, \
             patch("agent.judge") as judge, \
             patch("agent.save_eval_result") as save:
            self.invoke("公司食堂几点开门？")
        generate.assert_not_called()
        judge.assert_not_called()
        save.assert_called_once_with("公司食堂几点开门？", "未找到相关知识", None, None, "HANDOFF")

    def test_retrieval_exception(self):
        with patch("agent.semantic_search", side_effect=RuntimeError("检索失败")), \
             patch("agent.generate_answer") as generate, \
             patch("agent.judge") as judge, \
             patch("agent.save_eval_result") as save:
            self.invoke()
        generate.assert_not_called()
        judge.assert_not_called()
        save.assert_called_once_with("测试问题", None, None, None, "RETRIEVAL_ERROR")

    def test_generation_exception(self):
        with patch("agent.semantic_search", return_value="参考知识"), \
             patch("agent.generate_answer", side_effect=RuntimeError("生成失败")), \
             patch("agent.judge") as judge, \
             patch("agent.save_eval_result") as save:
            self.invoke()
        judge.assert_not_called()
        save.assert_called_once_with("测试问题", "参考知识", None, None, "GENERATION_ERROR")

    def test_empty_generation(self):
        with patch("agent.semantic_search", return_value="参考知识"), \
             patch("agent.generate_answer", return_value="   "), \
             patch("agent.judge") as judge, \
             patch("agent.save_eval_result") as save:
            self.invoke()
        judge.assert_not_called()
        save.assert_called_once_with("测试问题", "参考知识", None, None, "GENERATION_ERROR")

    def test_judge_exception(self):
        with patch("agent.semantic_search", return_value="参考知识"), \
             patch("agent.generate_answer", return_value="模型回答"), \
             patch("agent.judge", side_effect=ValueError("非法标签")), \
             patch("agent.save_eval_result") as save:
            self.invoke()
        save.assert_called_once_with("测试问题", "参考知识", "模型回答", None, "JUDGE_ERROR")

    def test_jsonl_persistence_unicode_and_append(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "outputs" / "agent_pipeline_results.jsonl"
            with patch.object(agent, "RESULTS_PATH", path), contextlib.redirect_stdout(io.StringIO()):
                self.assertTrue(agent.save_eval_result("密码重置", "请联系管理员", "已处理", "SUPPORTED", "EVALUATED"))
                self.assertTrue(agent.save_eval_result("食堂", "未找到相关知识", None, None, "HANDOFF"))
            records = [json.loads(row) for row in path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["question"], "密码重置")
        self.assertEqual(records[0]["status"], "EVALUATED")
        self.assertIsNone(records[1]["answer"])
        self.assertEqual(records[1]["status"], "HANDOFF")

    def test_jsonl_write_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(agent, "RESULTS_PATH", Path(tmp) / "output.jsonl"), \
                 patch("builtins.open", side_effect=OSError("模拟写入失败")), \
                 contextlib.redirect_stdout(io.StringIO()):
                saved = agent.save_eval_result("测试", None, None, None, "RETRIEVAL_ERROR")
        self.assertFalse(saved)

    def test_generation_uses_configured_model(self):
        fake_response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="测试答复"))])
        with patch("agent.client.chat.completions.create", return_value=fake_response) as create:
            result = agent.generate_answer("密码重置", "联系管理员")
        self.assertEqual(result, "测试答复")
        self.assertEqual(create.call_args.kwargs["model"], "gemma4:e2b")
        self.assertIn("联系管理员", create.call_args.kwargs["messages"][0]["content"])


if __name__ == "__main__":
    unittest.main()
