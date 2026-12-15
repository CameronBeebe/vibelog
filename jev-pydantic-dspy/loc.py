"""Lines of code a user writes to ask the same rubric through each stack (snippets/<stack>.py).

Counted: non-blank, non-comment lines. Shared helpers (rubric.py) are not counted.
"""
import json
from pathlib import Path

HERE = Path(__file__).parent


def count(path: Path) -> int:
    return sum(1 for line in path.read_text().splitlines() if line.strip() and not line.strip().startswith("#"))


if __name__ == "__main__":
    out = {p.stem: count(p) for p in sorted((HERE / "snippets").glob("*.py"))}
    print(out)
    (HERE / "results" / "loc.json").write_text(json.dumps(out, indent=1))
