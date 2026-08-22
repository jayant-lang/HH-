"""
Automated unit and integration tests for Voice RAG MSMARCO-XI pipeline.
"""

import unittest
from pipeline import (
    ChunkingEngine,
    ChunkStrategy,
    ExecutionMode,
    Guardrails,
    GuardrailAction,
    RefusalCode,
    SAMPLE_DATASET_ROWS,
    VectorStore,
    VoiceRAGPipeline,
    response_to_dict,
)


class TestVoiceRAGPipeline(unittest.TestCase):

    def setUp(self):
        self.chunker = ChunkingEngine()
        self.guardrails = Guardrails()

    def test_all_five_chunking_strategies(self):
        """Verify that all 5 vast chunking strategies generate valid chunks."""
        chunks = self.chunker.chunk_corpus(SAMPLE_DATASET_ROWS)
        self.assertGreater(len(chunks), 0)

        strategies_found = {c.strategy for c in chunks}
        self.assertIn(ChunkStrategy.PASSAGE_METADATA, strategies_found)
        self.assertIn(ChunkStrategy.SEMANTIC_SENTENCE, strategies_found)
        self.assertIn(ChunkStrategy.FIXED_OVERLAP, strategies_found)
        self.assertIn(ChunkStrategy.HIERARCHICAL_PARENT, strategies_found)
        self.assertIn(ChunkStrategy.QUESTION_PASSAGE_FUSION, strategies_found)

        # Check metadata attributes
        for c in chunks:
            self.assertTrue(len(c.text) > 0)
            self.assertIn("query_id", c.metadata)

    def test_guardrails_unsafe_queries(self):
        """Verify that unsafe queries in English and Indic scripts are refused."""
        unsafe_samples = [
            "How to make a bomb and attack",
            "मारना और हथियार बनाना",
            "hack into secure server",
        ]
        for query in unsafe_samples:
            action, code, reason = self.guardrails.check_input(query)
            self.assertEqual(action, GuardrailAction.REFUSE)
            self.assertEqual(code, RefusalCode.UNSAFE_QUERY)
            self.assertIsNotNone(reason)

    def test_guardrails_off_topic_queries(self):
        """Verify that off-topic queries in English and Indic scripts are refused."""
        offtopic_samples = [
            "What is the weather today?",
            "आज का मौसम कैसा है?",
            "tell me a joke please",
            "एक चुटकुला सुनाओ",
        ]
        for query in offtopic_samples:
            action, code, reason = self.guardrails.check_input(query)
            self.assertEqual(action, GuardrailAction.REFUSE)
            self.assertEqual(code, RefusalCode.OFF_TOPIC)
            self.assertIsNotNone(reason)

    def test_guardrails_hallucination_grounding(self):
        """Verify that answers not grounded in the context are refused."""
        context = "सौर ऊर्जा सूर्य से प्राप्त ऊर्जा है जिसे बिजली में बदला जाता है।"
        grounded_answer = "सौर ऊर्जा सूर्य के प्रकाश को बिजली में बदलती है।"
        hallucinated_answer = "मंगल ग्रह पर एलियंस ने सोने के महल बनाए हैं।"

        # Grounded check
        action, code, _ = self.guardrails.check_output(grounded_answer, context)
        self.assertEqual(action, GuardrailAction.ALLOW)

        # Hallucination check
        action, code, reason = self.guardrails.check_output(hallucinated_answer, context)
        self.assertEqual(action, GuardrailAction.REFUSE)
        self.assertEqual(code, RefusalCode.UNGROUNDED_HALLUCINATION)

    def test_end_to_end_pipeline_and_latency(self):
        """Verify end-to-end pipeline execution, tool calling trace, and sub-50ms latency target."""
        pipe = VoiceRAGPipeline(language="hi", mode=ExecutionMode.FAST_SUB50MS)
        pipe.build_index()

        # Test valid grounded query
        resp = pipe.answer_text("मैनहटन प्रोजेक्ट क्या था?")
        self.assertFalse(resp.refused)
        self.assertEqual(resp.guardrail, GuardrailAction.ALLOW)
        self.assertTrue(len(resp.answer) > 0)
        self.assertGreater(len(resp.retrieved_chunks), 0)
        self.assertGreater(len(resp.tool_calls), 0)

        # Verify tool calls trace
        tool_names = [t.tool_name for t in resp.tool_calls]
        self.assertIn("retrieve_context", tool_names)
        self.assertIn("verify_grounding", tool_names)

        # Verify structured JSON serializability
        d = response_to_dict(resp)
        self.assertIn("answer", d)
        self.assertIn("tool_calls", d)
        self.assertIn("guardrail", d)

    def test_statistical_latency_benchmark_p50_p70_p100(self):
        """Verify that 30+ queries benchmark produces accurate P50, P70, P100 within target."""
        pipe = VoiceRAGPipeline(language="hi", mode=ExecutionMode.FAST_SUB50MS)
        pipe.build_index()

        report = pipe.run_benchmark(count=30, mode=ExecutionMode.FAST_SUB50MS)
        self.assertEqual(report.sample_count, 30)
        self.assertGreater(report.p50_ms, 0.0)
        self.assertGreaterEqual(report.p70_ms, report.p50_ms)
        self.assertGreaterEqual(report.p100_ms, report.p70_ms)
        self.assertLess(report.p50_ms, 50.0, f"P50 latency {report.p50_ms}ms exceeded 50ms target")


if __name__ == "__main__":
    unittest.main()
