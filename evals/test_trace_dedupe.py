"""Tests for evals/trace_dedupe.py: exact round-trip, preserved repeated identical actions, compression stats."""
import contextlib
import io
import json
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trace_dedupe as td  # noqa: E402

SYS = {"role": "system", "content": "You are an agent."}
USER = {"role": "user", "content": "Fetch the page."}
CALL = {"role": "assistant", "tool_calls": [{"name": "retry_fetch", "args": {"url": "https://example.test", "n": 1}}]}
RES = {"role": "tool", "name": "retry_fetch", "content": "timeout"}


def cumulative_trace():
    """3 turns, each resending full history; the agent genuinely called retry_fetch twice with identical args."""
    h1 = [SYS, USER, CALL, RES]
    h2 = h1 + [CALL, RES]                       # second, real, identical retry
    h3 = h2 + [{"role": "assistant", "content": "Gave up after 2 retries."}]
    return [{"turn": i, "model": "m", "messages": h, "meta": {"nested": {"k": [1, 2.0, True]}}}
            for i, h in enumerate((h1, h2, h3), 1)]


class RoundTripTests(unittest.TestCase):
    def roundtrip(self, records):
        table, deduped = td.dedupe(records)
        table2, deduped2 = td.from_lines(td.to_lines(table, deduped))   # through the on-disk form
        back = td.reconstruct(table2, deduped2)
        self.assertEqual(back, records)
        self.assertEqual([json.dumps(r) for r in back], [json.dumps(r) for r in records])  # key order + types exact
        return table, deduped

    def test_repeated_identical_tool_calls_keep_order_and_multiplicity(self):
        records = cumulative_trace()
        table, deduped = self.roundtrip(records)
        self.assertEqual(len(table), 5)              # SYS, USER, CALL, RES, final
        refs3 = deduped[2]["message_refs"]
        self.assertEqual(len(refs3), 7)
        self.assertEqual(refs3[2], refs3[4])          # both real retries kept, same id twice
        self.assertEqual(refs3[3], refs3[5])
        self.assertEqual(sum(table[i] == CALL for i in refs3), 2)
        self.assertEqual(deduped[0]["message_refs_key"], "messages")
        self.assertEqual(list(deduped[0])[:4], ["turn", "model", "message_refs", "meta"])  # key position kept

    def test_conversation_key_passthrough_and_reserved_collisions(self):
        records = [
            {"conversation": [USER, USER], "id": 1},
            {"no_messages": True, "nested": {"a": [{"b": None}]}},
            {"messages": "not a list"},
            {"message_refs": ["x"], "messages": [USER]},           # collides with a reserved key
            {td.RAW: {"looks": "raw"}},
            {td.TABLE: {"version": 1, "messages": {}}},
            [1, 2, 3], "string record", 7, None,
            {"messages": [], "conversation": [CALL]},
            {"messages": [{"a": 1, "b": 2}, {"b": 2, "a": 1}, {"a": 1.0, "b": 2}, {"a": True, "b": 2}]},
        ]
        table, deduped = self.roundtrip(records)
        self.assertEqual(deduped[0]["message_refs_key"], "conversation")
        self.assertEqual(len(set(deduped[-1]["message_refs"])), 4)  # key order and 1/1.0/true stay distinct
        self.assertIn(td.RAW, deduped[3])

    def test_random_traces_roundtrip(self):
        rng = random.Random(7)
        pool = [SYS, USER, CALL, RES, {"role": "user", "content": "ü ✓ 漢"}, {"x": [1, {"y": None}]}, "plain", 3]
        for _ in range(50):
            hist, records = [], []
            for t in range(rng.randint(0, 6)):
                hist = hist + [rng.choice(pool) for _ in range(rng.randint(0, 3))]
                key = rng.choice(td.LIST_KEYS)
                records.append({"t": t, key: list(hist), "extra": rng.random()})
            self.roundtrip(records)

    def test_bad_header_rejected(self):
        with self.assertRaises(ValueError):
            td.from_lines(['{"turn": 1}'])
        with self.assertRaises(ValueError):
            td.from_lines([json.dumps({td.TABLE: {"version": 99, "messages": {}}})])


class StatsAndCliTests(unittest.TestCase):
    def test_stats_report_compression(self):
        records = cumulative_trace()
        table, deduped = td.dedupe(records)
        s = td.stats(records, table, deduped)
        self.assertEqual((s["unique_messages"], s["total_message_refs"], s["records"]), (5, 17, 3))
        self.assertLess(s["deduped_bytes"], s["raw_bytes"])
        self.assertGreater(s["reduction_factor"], 1.0)

    def test_cli_dedupe_stats_and_reconstruct(self):
        records = cumulative_trace() * 3
        with tempfile.TemporaryDirectory() as tmp:
            src, mid, back = (os.path.join(tmp, n) for n in ("in.jsonl", "d.jsonl", "back.jsonl"))
            with open(src, "w") as fh:
                fh.write("\n".join(json.dumps(r) for r in records) + "\n\n")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(td.main([src, "--out", mid, "--stats"]), 0)
            st = json.loads(buf.getvalue())
            for k in ("raw_bytes", "deduped_bytes", "reduction_factor", "unique_messages", "total_message_refs"):
                self.assertIn(k, st)
            self.assertEqual(td.main(["--reconstruct", mid, "--out", back]), 0)
            with open(back) as fh:
                self.assertEqual([json.loads(l) for l in fh], records)
            with self.assertRaises(SystemExit):
                td.main([])
            with self.assertRaises(SystemExit):
                td.main([src, "--reconstruct", mid])

    def test_serialized_roundtrip_preserves_unicode_line_separators(self):
        records = [{"turn": 1, "messages": [{"role": "user", "text": "line1\u2028line2\u2029end"}]}]
        with tempfile.TemporaryDirectory() as tmp:
            src, mid, back = (os.path.join(tmp, n) for n in ("in.jsonl", "d.jsonl", "back.jsonl"))
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(records[0], ensure_ascii=False) + "\n")
            self.assertEqual(td.main([src, "--out", mid]), 0)
            self.assertEqual(td.main(["--reconstruct", mid, "--out", back]), 0)
            rebuilt = [json.loads(l) for l in td._read(back) if l.strip()]
            self.assertEqual(rebuilt, records)


if __name__ == "__main__":
    unittest.main()
