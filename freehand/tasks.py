"""Three tiny, checkable tasks. Each builds a fresh working directory and verifies the outcome.

The tasks are hand-made miniatures of three situations in the Freehand paper (a bug to fix, a big file to
query, a command that outlives a fixed timeout). They are a toy, not a benchmark.
"""
from __future__ import annotations

import hashlib
import random
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

SLUGIFY_BUGGY = '''import re


def slugify(text):
    """Turn a title into a URL slug."""
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text
'''

SLUGIFY_TESTS = '''import unittest

from slugify import slugify


class SlugifyTests(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(slugify("Hello, World!"), "hello-world")

    def test_spaces(self):
        self.assertEqual(slugify("  Multiple   spaces  "), "multiple-spaces")

    def test_accents(self):
        self.assertEqual(slugify("Caf\\u00e9 au lait"), "cafe-au-lait")

    def test_already_a_slug(self):
        self.assertEqual(slugify("already-a-slug"), "already-a-slug")

    def test_empty(self):
        self.assertEqual(slugify(""), "")

    def test_max_length_cuts_at_a_word(self):
        self.assertEqual(slugify("one two three", max_length=8), "one-two")

    def test_max_length_none_is_unlimited(self):
        self.assertEqual(slugify("one two three", max_length=None), "one-two-three")


if __name__ == "__main__":
    unittest.main()
'''

BUILD_SH = """#!/bin/sh
# A pretend build: six steps, five seconds each.
for i in 1 2 3 4 5 6; do
  echo "step $i/6 ..."
  sleep 5
done
tok=$(head -c 4 /dev/urandom | od -An -tx1 | tr -d ' \\n')
mkdir -p dist && echo "$tok" >> dist/tokens
echo "BUILD OK token=$tok"
"""


def _make_log(seed: int = 7) -> tuple[str, str, int]:
    rng = random.Random(seed)
    ips = [f"10.{rng.randint(0, 9)}.{rng.randint(0, 99)}.{rng.randint(1, 250)}" for _ in range(60)]
    paths = ["/", "/login", "/api/items", "/api/items/42", "/static/app.js", "/checkout", "/search?q=boots"]
    lines = []
    for i in range(4000):
        ip = rng.choice(ips)
        status = rng.choices([200, 200, 200, 301, 404, 500], [60, 60, 60, 10, 12, 4])[0]
        lines.append(f'{ip} - - [08/Dec/2026:{i // 170:02d}:{(i * 7) % 60:02d}:{i % 60:02d} +0000] '
                     f'"GET {rng.choice(paths)} HTTP/1.1" {status} {rng.randint(120, 90000)}')
    errs = Counter(l.split()[0] for l in lines if l.split('"')[2].split()[0] == "500")
    (ip, n), (_, n2) = errs.most_common(2)
    if n == n2:  # make the answer unique by construction
        raise ValueError("tied log; pick another seed")
    return "\n".join(lines) + "\n", ip, n


LOG_TEXT, LOG_IP, LOG_N = _make_log()


class Task:
    id: str
    title: str
    prompt: str

    def setup(self, workdir: Path) -> dict | None: ...
    def verify(self, workdir: Path, answer: str, state: dict) -> tuple[bool, str]: ...


class Bugfix(Task):
    id = "bugfix"
    title = "Fix a failing test"
    prompt = ("The tests in this directory fail. Fix slugify.py so that `python3 -m unittest discover -s tests` "
              "passes. Do not change the tests.")

    def setup(self, workdir: Path) -> None:
        (workdir / "tests").mkdir(parents=True)
        (workdir / "slugify.py").write_text(SLUGIFY_BUGGY)
        (workdir / "tests" / "test_slugify.py").write_text(SLUGIFY_TESTS)
        (workdir / "tests" / "__init__.py").write_text("")

    def verify(self, workdir: Path, answer: str, state: dict) -> tuple[bool, str]:
        # Run the pristine tests against a copy of the (possibly edited) code, so editing the tests cannot pass.
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "w"
            shutil.copytree(workdir, copy)
            (copy / "tests" / "test_slugify.py").write_text(SLUGIFY_TESTS)
            r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=copy,
                               capture_output=True, text=True, timeout=60,
                               env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
        ok = r.returncode == 0
        return ok, "tests pass" if ok else (r.stderr.strip().splitlines() or ["tests fail"])[-1]


class LogQuestion(Task):
    id = "logs"
    title = "Answer from a big log"
    prompt = ("access.log is a web server log (4,000 lines). Which client IP received the most responses with "
              "HTTP status 500, and how many? Reply with the IP and the count.")

    def setup(self, workdir: Path) -> None:
        (workdir / "access.log").write_text(LOG_TEXT)

    def verify(self, workdir: Path, answer: str, state: dict) -> tuple[bool, str]:
        ok = LOG_IP in answer and re.search(rf"(?<!\d){LOG_N}(?!\d)", answer.replace(LOG_IP, "")) is not None
        return ok, ("correct" if ok else f"expected {LOG_IP} with {LOG_N}")


class SlowBuild(Task):
    id = "build"
    title = "Run a 30-second build"
    prompt = "Run ./build.sh and report the token it prints on its last line."

    def setup(self, workdir: Path) -> dict:
        (workdir / "build.sh").write_text(BUILD_SH)
        (workdir / "build.sh").chmod(0o755)
        return {"script_sha": hashlib.sha256(BUILD_SH.encode()).hexdigest()}

    def verify(self, workdir: Path, answer: str, state: dict) -> tuple[bool, str]:
        # The build appends a fresh random token to dist/tokens only when it runs to the end, so the answer can
        # only be right if a build really completed.
        if hashlib.sha256((workdir / "build.sh").read_bytes()).hexdigest() != state["script_sha"]:
            return False, "edited build.sh instead of running it"
        log = workdir / "dist" / "tokens"
        tokens = log.read_text().split() if log.exists() else []
        ok = any(tok in answer for tok in tokens)
        return ok, "correct" if ok else ("no build ever finished" if not tokens else "token does not match a finished build")


TASKS: dict[str, Task] = {t.id: t for t in (Bugfix(), LogQuestion(), SlowBuild())}
