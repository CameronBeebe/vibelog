"""Offline tests: no network, no API key. Run with `python3 -m unittest -v`."""
import json
import os
import tempfile
import unittest
from pathlib import Path

import build_page_data
import harness
import tasks


def tool_call(name, **args):
    return {"id": "c1", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}


def scripted(*messages):
    """A fake chat_fn that replays assistant messages."""
    it = iter(messages)

    def fn(model, items, tools):
        m = next(it)
        return {"choices": [{"message": m}], "usage": {"prompt_tokens": 100, "completion_tokens": 10, "cost": 0.001}}
    return fn


class VerifierTests(unittest.TestCase):
    def test_bugfix_fails_before_and_passes_after_a_fix(self):
        t = tasks.TASKS["bugfix"]
        with tempfile.TemporaryDirectory() as d:
            w = Path(d)
            t.setup(w)
            self.assertFalse(t.verify(w, "", {})[0])
            (w / "slugify.py").write_text(
                "import re, unicodedata\n"
                "def slugify(text, max_length=None):\n"
                "    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()\n"
                "    text = re.sub(r'[^a-z0-9]+', '-', text).strip('-')\n"
                "    if max_length is not None and len(text) > max_length:\n"
                "        text = text[:max_length + 1]\n"
                "        text = text.rsplit('-', 1)[0] if '-' in text else text[:max_length]\n"
                "    return text.strip('-')\n")
            self.assertTrue(t.verify(w, "", {})[0])
            # editing the tests cannot make a wrong fix pass
            (w / "slugify.py").write_text("def slugify(text, max_length=None):\n    return text\n")
            (w / "tests" / "test_slugify.py").write_text("import unittest\n")
            self.assertFalse(t.verify(w, "", {})[0])

    def test_logs_answer_must_name_the_ip_and_the_count(self):
        t = tasks.TASKS["logs"]
        ip, n = tasks.LOG_IP, tasks.LOG_N
        self.assertTrue(t.verify(Path("."), f"{ip} with {n} responses", {})[0])
        self.assertFalse(t.verify(Path("."), f"{ip} with {n + 1} responses", {})[0])
        self.assertFalse(t.verify(Path("."), f"10.0.0.1 with {n} responses", {})[0])

    def test_log_answer_is_unique(self):
        from collections import Counter
        c = Counter(l.split()[0] for l in tasks.LOG_TEXT.splitlines() if l.split('"')[2].split()[0] == "500")
        top = c.most_common(2)
        self.assertGreater(top[0][1], top[1][1])
        self.assertEqual(top[0], (tasks.LOG_IP, tasks.LOG_N))

    def test_build_needs_a_finished_build_and_an_unedited_script(self):
        t = tasks.TASKS["build"]
        with tempfile.TemporaryDirectory() as d:
            w = Path(d)
            state = t.setup(w)
            self.assertEqual(t.verify(w, "token abcd1234", state)[1], "no build ever finished")
            (w / "dist").mkdir()
            (w / "dist" / "tokens").write_text("abcd1234\n")
            self.assertTrue(t.verify(w, "token abcd1234", state)[0])
            self.assertFalse(t.verify(w, "token 00000000", state)[0])
            (w / "build.sh").write_text("#!/bin/sh\necho hi\n")
            self.assertFalse(t.verify(w, "token abcd1234", state)[0])


class SandboxTests(unittest.TestCase):
    def test_commands_get_a_clean_environment_and_no_network(self):
        os.environ["OPENROUTER_API_KEY"] = "sk-test-secret"
        try:
            with tempfile.TemporaryDirectory() as d:
                sb = harness.Sandbox(Path(d))
                has_bwrap = sb.pid is not None
                try:
                    cmd = "env; echo net=$(curl -s -m 2 https://example.com | wc -c)" if has_bwrap else "env"
                    out, timed_out = sb.run(cmd, 20)
                finally:
                    sb.close()
            self.assertFalse(timed_out)
            self.assertNotIn("sk-test", out)
            self.assertNotIn("OPENROUTER", out)
            if has_bwrap:
                self.assertIn("net=0", out)
        finally:
            del os.environ["OPENROUTER_API_KEY"]

    def test_timeout_kills_the_command(self):
        with tempfile.TemporaryDirectory() as d:
            sb = harness.Sandbox(Path(d))
            try:
                out, timed_out = sb.run("echo start; sleep 30", 2)
            finally:
                sb.close()
        self.assertTrue(timed_out)
        self.assertIn("start", out)

    def test_a_background_job_survives_into_the_next_command(self):
        with tempfile.TemporaryDirectory() as d:
            sb = harness.Sandbox(Path(d))
            try:
                sb.run("nohup sh -c 'sleep 2; echo done > bg.txt' >/dev/null 2>&1 &", 10)
                sb.run("sleep 3", 10)
                out, _ = sb.run("cat bg.txt", 10)
            finally:
                sb.close()
        self.assertIn("done", out)


class LoopTests(unittest.TestCase):
    def test_minimal_harness_runs_a_tool_then_answers(self):
        task = tasks.TASKS["logs"]
        fake = scripted(
            {"role": "assistant", "content": None, "tool_calls": [tool_call(
                "bash", command="grep -c ' 500 ' access.log", timeout_s=30)]},
            {"role": "assistant", "content": f"{tasks.LOG_IP} with {tasks.LOG_N}"})
        r = harness.run_agent("minimal", "fake/model", task, chat_fn=fake)
        self.assertTrue(r["success"])
        self.assertEqual((r["turns"], r["tool_calls"], r["status"]), (2, 1, "done"))
        self.assertAlmostEqual(r["cost_usd"], 0.002)
        self.assertIn("meter", json.dumps(r["steps"]).replace("[turn", "meter [turn"))  # the meter line reached the model

    def test_scaffolded_harness_kills_a_long_command(self):
        task = tasks.TASKS["build"]
        old = harness.SCAFFOLD_TIMEOUT_S
        harness.SCAFFOLD_TIMEOUT_S = 2
        try:
            fake = scripted(
                {"role": "assistant", "content": None, "tool_calls": [tool_call("run_command", command="./build.sh")]},
                {"role": "assistant", "content": "gave up"})
            r = harness.run_agent("scaffolded", "fake/model", task, chat_fn=fake)
        finally:
            harness.SCAFFOLD_TIMEOUT_S = old
        self.assertFalse(r["success"])
        self.assertIn("killed", r["steps"][0]["out"])

    def test_a_model_edit_of_transcript_json_is_adopted(self):
        task = tasks.TASKS["logs"]
        seen = {}

        def fn(model, items, tools):
            seen.setdefault("calls", []).append(json.dumps(items))
            n = len(seen["calls"])
            if n == 1:
                sys_prompt = items[0]["content"]
                marker = "Your editable context is stored in "
                tpath = sys_prompt.split(marker, 1)[1].split(". ", 1)[0]
                cmd = (f"python3 - <<'EOF'\nimport json\np={tpath!r}\nd=json.load(open(p))\n"
                       "d['items']=[{'role':'user','content':'SHORTENED HISTORY'}]\njson.dump(d,open(p,'w'))\nEOF")
                m = {"role": "assistant", "content": None, "tool_calls": [tool_call("bash", command=cmd)]}
            else:
                m = {"role": "assistant", "content": "done"}
            return {"choices": [{"message": m}], "usage": {"prompt_tokens": 1, "completion_tokens": 1, "cost": 0}}

        r = harness.run_agent("minimal", "fake/model", task, chat_fn=fn)
        self.assertEqual(r["context_edits"], 1)
        self.assertIn("SHORTENED HISTORY", seen["calls"][1])
        self.assertNotIn("access.log is a web server log", seen["calls"][1])  # the original task text was cut

    def test_safe_handles_work_prefix_and_rejects_escape(self):
        with tempfile.TemporaryDirectory() as d:
            w = Path(d)
            (w / "slugify.py").write_text("x = 1\n")
            self.assertEqual(harness._safe(w, "/work/slugify.py"), (w / "slugify.py").resolve())
            self.assertEqual(harness._safe(w, "/work"), w.resolve())
            self.assertIsNone(harness._safe(w, "../etc/passwd"))

    def test_length_finish_reason_marks_truncated(self):
        task = tasks.TASKS["logs"]

        def fn(model, items, tools):
            return {"choices": [{"message": {"role": "assistant", "content": ""}, "finish_reason": "length"}],
                    "usage": {"prompt_tokens": 100, "completion_tokens": 4000, "cost": 0.01}}

        r = harness.run_agent("minimal", "fake/model", task, sandbox=False, chat_fn=fn)
        self.assertEqual(r["status"], "truncated")
        self.assertFalse(r["success"])
        self.assertTrue(any("finish_reason=length" in n for n in r["notes"]))


class PageDataTests(unittest.TestCase):
    def test_summary_and_table(self):
        def run(h, ok, cost, rep):
            return {"task": "logs", "size": "small", "harness": h, "success": ok, "cost_usd": cost, "turns": 3,
                    "tool_calls": 2, "seconds": 5.0, "status": "done", "why": "correct", "rep": rep,
                    "steps": [{"k": "tool", "t": "ls", "out": "x", "cost": cost}]}
        cells = build_page_data.summarise([run("minimal", True, 0.002, 1), run("minimal", False, 0.004, 2),
                                           run("scaffolded", True, 0.01, 1)])
        c = cells["logs|small|minimal"]
        self.assertEqual((c["n"], c["passed"]), (2, 1))
        self.assertAlmostEqual(c["mean_cost"], 0.003)
        self.assertIn("1/2 · 0.30¢", build_page_data.table_html(cells))


if __name__ == "__main__":
    unittest.main()
