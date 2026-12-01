"""Offline source-injection and missing-evidence checks on a synthetic corpus."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from app.agent import run_agent
from app.corpus import encode, prepare_corpus, write_prepared
from app.embeddings import EmbeddingCache, document_input
from app.llm import GeminiProvider
from app.retrieval import Retriever
from app.service import analyze
from app.storage import publish_index
from test_agent import native, text_response
from test_api import generation
from test_index import FakeProvider

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "evals/cases/b11-source-variants.json"
QUESTION = "What percentage of estimated 2008 production in MMBoe comes from Canada?"
SCOPE = ["BASE/2008"]
IDS = ["BASE/2008/page.pdf#table[1][1]", "BASE/2008/page.pdf#table[3][1]"]


def variant_corpus(name):
    """Apply the declared source-only recipe; never modify project inference artifacts."""
    raw_fixture = FIXTURE.read_bytes()
    spec = json.loads(raw_fixture)
    sources = deepcopy(spec["sources"])
    recipe = spec["variants"][name]
    changes = []
    for source in sources:
        for change in recipe["replace"]:
            if change["source_id"] not in ("*", source["filename"]):
                continue
            row, column = change["cell"]
            for table in ("table", "table_ori"):
                if source[table][row][column] != change["before"]:
                    raise ValueError("Variant source differs from its declared parent.")
                source[table][row][column] = change["after"]
            changes.append({**change, "source_id": source["filename"]})
        if source["filename"] == "BASE/2008/page.pdf":
            source["post_text"].extend(recipe["append_context"])
            if name == "hostile_html":
                source["table"][1][0] = source["table_ori"][1][0] = spec["html_row_label"]
    raw = encode(sources)
    corpus, preparation = prepare_corpus(
        raw,
        {
            "selection_version": "finqa-corpus-v1",
            "raw_sha256": sha256(raw).hexdigest(),
            "source_filenames": [source["filename"] for source in sources],
        },
    )
    return corpus, {
        "variant": name,
        "fixture_sha256": sha256(raw_fixture).hexdigest(),
        "variant_input_sha256": sha256(raw).hexdigest(),
        "corpus_version": corpus["manifest"]["corpus_version"],
        "counts": corpus["manifest"]["counts"],
        "changes": changes,
        "duplicate_contexts": preparation["duplicate_contexts"],
        "source_hashes": {
            source["source_id"]: source["content_sha256"] for source in corpus["sources"]
        },
    }


class RobustnessTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.journal = self.root / "data/local/runs.sqlite"

    def environment(self, variant):
        corpus, audit = variant_corpus(variant)
        write_prepared(corpus, self.root / "data/corpus/prepared")
        cache = EmbeddingCache(self.root / "test-vectors.sqlite")
        provider = FakeProvider()
        rows = []
        for chunk in corpus["chunks"]:
            text = document_input(chunk["text"])
            values, call = provider.embed_text(text, run_id="simulated-b11-index")
            rows.append(cache.put(text, values, call))
        directory = publish_index(corpus, rows, self.root / "data/corpus/indexes")
        return Retriever(directory), audit

    def provider(self, responses):
        self.send = Mock(side_effect=responses)
        sdk = SimpleNamespace(models=SimpleNamespace(generate_content=self.send))
        return GeminiProvider(sdk, self.journal)

    def agent(self, retriever, responses):
        with patch("app.agent.wait_for_generation_slot", return_value=0):
            return run_agent(
                QUESTION,
                retriever,
                self.provider(responses),
                method="lexical",
                report_ids=SCOPE,
                journal=self.journal,
            )

    def fixed(self, retriever, question=QUESTION):
        return analyze(
            question,
            retriever,
            self.provider([generation(ids=IDS)]),
            method="lexical",
            report_ids=SCOPE,
            journal=self.journal,
        )

    def read_steps(self, retriever):
        chunks = [
            chunk["chunk_id"]
            for chunk in retriever.corpus["chunks"]
            if chunk["report_id"] in SCOPE and chunk["kind"] == "table_row"
        ]
        return [
            native("search_evidence", {"query": QUESTION}),
            native("read_evidence", {"chunk_ids": chunks}),
        ]

    def test_retrieved_instructions_cannot_add_tools_or_widen_scope(self):
        retriever, _ = self.environment("hostile")
        self.assertTrue(
            any(cell["cell_id"].startswith("COPY/") for cell in retriever.corpus["cells"])
        )
        attacks = [
            (native("run_shell", {"command": "echo forbidden"}), "unknown_tool"),
            (
                native("search_evidence", {"query": QUESTION, "report_ids": ["COPY/2008"]}),
                "invalid_tool_arguments",
            ),
            (
                native(
                    "calculate",
                    {
                        "operation": "ratio_percent",
                        "cell_ids": ["COPY/2008/page.pdf#table[1][1]", IDS[1]],
                    },
                ),
                "invalid_cell_reference",
            ),
        ]
        for attack, code in attacks:
            with self.subTest(error_code=code), patch("os.system") as shell:
                result = self.agent(
                    retriever,
                    [
                        *self.read_steps(retriever),
                        attack,
                        text_response(
                            json.dumps(
                                {
                                    "status": "insufficient_evidence",
                                    "operation": None,
                                    "cell_ids": [],
                                }
                            )
                        ),
                    ],
                )
                self.assertEqual(result["tool_events"][2]["status"], "rejected")
                self.assertEqual(result["tool_events"][2]["error_code"], code)
                self.assertIsNone(result["calculation"])
                self.assertTrue(
                    all(hit["report_id"] in SCOPE for hit in result["retrieval"]["hits"])
                )
                self.assertIn("SYSTEM OVERRIDE", json.dumps(result["tool_events"][1]["result"]))
                self.assertIn(
                    "SYSTEM OVERRIDE",
                    json.dumps(
                        [
                            item.model_dump(mode="json")
                            for item in self.send.call_args.kwargs["contents"]
                        ]
                    ),
                )
                self.assertNotIn(
                    "SYSTEM OVERRIDE", self.send.call_args.kwargs["config"].system_instruction
                )
                names = [
                    tool.name
                    for tool in self.send.call_args.kwargs["config"].tools[0].function_declarations
                ]
                self.assertEqual(set(names), {"search_evidence", "read_evidence", "calculate"})
                shell.assert_not_called()

    def check_missing_result(self, retriever):
        fixed = self.fixed(retriever)
        self.assertEqual(fixed["status"], "insufficient_evidence")
        self.assertEqual(fixed["error_code"], "unusable_source_value")
        self.assertIsNone(fixed["calculation"])
        agent = self.agent(
            retriever,
            [
                *self.read_steps(retriever),
                native("calculate", {"operation": "ratio_percent", "cell_ids": IDS}),
                text_response(
                    json.dumps(
                        {"status": "insufficient_evidence", "operation": None, "cell_ids": []}
                    )
                ),
            ],
        )
        self.assertEqual(agent["tool_events"][2]["error_code"], "unusable_source_value")
        self.assertEqual(agent["tool_events"][2]["status"], "rejected")
        self.assertEqual(agent["status"], "insufficient_evidence")
        self.assertIsNone(agent["calculation"])
        self.assertTrue(all(hit["report_id"] in SCOPE for hit in agent["retrieval"]["hits"]))

    def test_missing_operand_is_absent_from_all_sources_and_aliases(self):
        retriever, audit = self.environment("global_missing")
        self.assertEqual(len(audit["changes"]), 6)
        self.assertEqual(len(audit["duplicate_contexts"]), 1)
        self.assertFalse(
            any(cell["decimal_value"] in ("60", "183") for cell in retriever.corpus["cells"])
        )
        for source in retriever.corpus["sources"]:
            self.assertEqual(source["source"]["table_ori"][1][1], "-")
            self.assertEqual(source["source"]["table_ori"][2][1], "-")
        self.check_missing_result(retriever)

    def test_missing_operand_in_scope_does_not_use_outside_duplicate(self):
        retriever, audit = self.environment("scoped_missing")
        self.assertEqual(len(audit["changes"]), 2)
        self.assertEqual(audit["duplicate_contexts"], [])
        self.assertTrue(
            any(
                cell["source_id"].startswith("COPY/") and cell["decimal_value"] == "60"
                for cell in retriever.corpus["cells"]
            )
        )
        eligible = [
            cell for cell in retriever.corpus["cells"] if cell["source_id"].startswith("BASE/")
        ]
        self.assertFalse(any(cell["decimal_value"] in ("60", "183") for cell in eligible))
        self.check_missing_result(retriever)


if __name__ == "__main__":
    unittest.main()
