"""Offline semantic search tests with deterministic synthetic embeddings."""
import contextlib
import io
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import retrieval


VECTOR_MAP = {
    "连接失败": (1.0, 0.0, 0.0),
    "安装失败": (0.0, 1.0, 0.0),
    "告警": (-1.0, 0.0, 0.0),
    "密码重置": (0.0, -1.0, 0.0),
    "客户端安装失败": (0.0, 1.0, 0.0),
    "公司食堂几点开门？": (0.0, 0.0, 1.0),
}


def embed(**kwargs):
    assert kwargs["model"] == "qwen3-embedding:0.6b"
    return SimpleNamespace(data=[SimpleNamespace(embedding=VECTOR_MAP[kwargs["input"]])])


class SemanticSearchTests(unittest.TestCase):
    def setUp(self):
        retrieval.knowledge_vector_cache.clear()

    def test_cosine_similarity(self):
        self.assertAlmostEqual(retrieval.cosine_similarity((1, 0), (1, 0)), 1)
        self.assertAlmostEqual(retrieval.cosine_similarity((1, 0), (0, 1)), 0)

    def test_hit_and_no_hit(self):
        with patch("retrieval.client.embeddings.create", side_effect=embed), contextlib.redirect_stdout(io.StringIO()):
            hit = retrieval.semantic_search("客户端安装失败")
            miss = retrieval.semantic_search("公司食堂几点开门？")
        self.assertEqual(hit, "请检查系统兼容性、安装权限和安装日志。")
        self.assertEqual(miss, "未找到相关知识")

    def test_knowledge_embedding_cache(self):
        with patch("retrieval.client.embeddings.create", side_effect=embed) as create, contextlib.redirect_stdout(io.StringIO()):
            retrieval.semantic_search("客户端安装失败")
            self.assertEqual(create.call_count, 5)  # question + four KB keywords
            retrieval.semantic_search("客户端安装失败")
            self.assertEqual(create.call_count, 6)  # only new question embedding
        self.assertEqual(len(retrieval.knowledge_vector_cache), 4)


if __name__ == "__main__":
    unittest.main()
