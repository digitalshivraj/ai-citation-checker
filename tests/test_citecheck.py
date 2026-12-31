import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from citecheck.__main__ import main
from citecheck.detect import Brand, host, judge, within
from citecheck.engines import parse_anthropic, parse_openai, parse_perplexity
from citecheck.report import build_report

ROOT = Path(__file__).resolve().parent.parent
ACME = Brand(["Acme Dental", "Acme"], ["https://www.acmedental.co.uk/"])


class Detect(unittest.TestCase):
    def test_host_strips_scheme_www_port_and_case(self):
        self.assertEqual(host("https://www.Shop.Example.co.uk:443/x?y=1"), "shop.example.co.uk")
        self.assertEqual(host("example.com/page"), "example.com")

    def test_subdomains_count_and_lookalikes_do_not(self):
        self.assertTrue(within("blog.acmedental.co.uk", "acmedental.co.uk"))
        self.assertFalse(within("notacmedental.co.uk", "acmedental.co.uk"))
        self.assertFalse(within("acmedental.co.uk.evil.com", "acmedental.co.uk"))

    def test_cited_by_source_with_rank_and_rivals_in_order(self):
        v = judge("Try Bright Smile.", ["https://brightsmile.com/a", "https://www.reddit.com/r/x", "https://blog.acmedental.co.uk/p",
                                        "https://brightsmile.com/b"], ACME)
        self.assertEqual((v.cited, v.named, v.rank), (True, False, 3))
        self.assertEqual((v.competitors, v.platforms), (["brightsmile.com"], ["reddit.com"]))

    def test_a_link_written_in_the_answer_counts_as_a_citation(self):
        v = judge("See https://acmedental.co.uk/implants). Good.", [], ACME)
        self.assertEqual((v.cited, v.rank), (True, 1))

    def test_named_needs_the_whole_word_in_any_case(self):
        self.assertTrue(judge("People like ACME DENTAL.", [], ACME).named)
        self.assertFalse(judge("Acmeville has many dentists.", [], ACME).named)

    def test_absent_when_neither_cited_nor_named(self):
        v = judge("Bright Smile is popular.", ["https://brightsmile.com"], ACME)
        self.assertEqual((v.cited, v.named, v.rank), (False, False, None))


class Engines(unittest.TestCase):
    """Fixtures are in the shape each provider documents for its API."""

    def test_perplexity_reads_search_results_then_falls_back_to_citations(self):
        new = {"choices": [{"message": {"content": "A"}}], "search_results": [{"title": "t", "url": "https://a.com/1", "date": "2026-01-01"}]}
        old = {"choices": [{"message": {"content": "B"}}], "citations": ["https://b.com/1", "https://b.com/1"]}
        self.assertEqual(parse_perplexity(new).sources, ["https://a.com/1"])
        self.assertEqual((parse_perplexity(old).text, parse_perplexity(old).sources), ("B", ["https://b.com/1"]))

    def test_openai_collects_url_citations_from_message_items_only(self):
        data = {"output": [
            {"type": "web_search_call", "id": "ws_1", "status": "completed", "action": {"type": "search", "queries": ["q"]}},
            {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "Hello", "annotations": [
                {"type": "url_citation", "start_index": 0, "end_index": 5, "url": "https://a.com/x", "title": "A"}]}]}]}
        ans = parse_openai(data)
        self.assertEqual((ans.text, ans.sources), ("Hello", ["https://a.com/x"]))

    def test_anthropic_puts_quoted_pages_before_pages_only_read(self):
        data = {"content": [
            {"type": "server_tool_use", "id": "srvtoolu_1", "name": "web_search", "input": {"query": "q"}},
            {"type": "web_search_tool_result", "tool_use_id": "srvtoolu_1", "content": [
                {"type": "web_search_result", "url": "https://read.com/1", "title": "R", "encrypted_content": "x"},
                {"type": "web_search_result", "url": "https://quoted.com/1", "title": "Q", "encrypted_content": "x"}]},
            {"type": "text", "text": "Part one. "},
            {"type": "text", "text": "Part two.", "citations": [
                {"type": "web_search_result_location", "url": "https://quoted.com/1", "title": "Q", "cited_text": "c", "encrypted_index": "i"}]}]}
        ans = parse_anthropic(data)
        self.assertEqual(ans.text, "Part one. Part two.")
        self.assertEqual(ans.sources, ["https://quoted.com/1", "https://read.com/1"])

    def test_anthropic_search_error_block_is_not_a_source(self):
        data = {"content": [{"type": "web_search_tool_result", "tool_use_id": "s", "content": {"type": "web_search_tool_result_error", "error_code": "max_uses_exceeded"}},
                            {"type": "text", "text": "No search."}]}
        self.assertEqual(parse_anthropic(data).sources, [])


class Report(unittest.TestCase):
    def test_sample_answers_and_failed_calls_are_not_counted(self):
        records = json.loads((ROOT / "examples/answers.json").read_text())
        report = build_report(records, Brand(["Northgate Dental"], ["northgate-dental.example"]))
        self.assertIn("Answers checked: 7", report)
        self.assertIn("**3 of 7 (43%)**", report)
        self.assertIn("Named you in the text: 4 of 7 (57%)", report)
        self.assertIn("Calls that failed and are not counted: 1", report)
        self.assertIn("| citydental-leeds.example | 4 |", report)

    def test_command_line_scores_saved_answers_without_any_key(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--name", "Northgate Dental", "--domain", "northgate-dental.example", "--answers", str(ROOT / "examples/answers.json")])
        self.assertEqual(code, 0)
        self.assertIn("| openai | 3 | 2 (67%) | 2 (67%) |", out.getvalue())


if __name__ == "__main__":
    unittest.main()
