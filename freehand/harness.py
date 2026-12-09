"""Two small agent harnesses over the same model API, to compare "the model decides" with "the harness decides".

  minimal    after Freehand (Zeng et al., arXiv:2612.02442): the authors' ~200-word prompt (MIT licensed, prompts/),
             one bash tool whose timeout the model sets, the history in an editable transcript.json, and a one-line
             meter after every turn.
  scaffolded a typical heavier harness written for this demo (NOT Codex, Claude Code or Gemini CLI): a long
             workflow prompt, five fixed tools, a fixed 12 s command timeout, output caps, a reminder every third
             turn, and automatic compaction past a token threshold.

Model calls go through OpenRouter, pinned to one provider that is on the Safety Retention tier, with
data_collection = deny and no fallbacks (same policy as the sciphi-api Worker). The API key is read from the
OPENROUTER_API_KEY environment variable and is never written anywhere; commands the model runs get a clean
environment inside a bubblewrap sandbox without network.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
API_URL = "https://openrouter.ai/api/v1/chat/completions"
PROVIDER_POLICY = {
    "order": ["google-vertex"],
    "only": ["google-vertex"],
    "allow_fallbacks": False,
    "data_collection": "deny",
    "require_parameters": True,
}
MAX_TURNS = 20
COST_CAP_USD = 0.25
SCAFFOLD_TIMEOUT_S = 12
SCAFFOLD_OUTPUT_CAP = 4000
SCAFFOLD_READ_CAP = 20000
SCAFFOLD_COMPACT_AT_TOKENS = 20000
OUT_CAP = 20000  # the minimal harness truncates very long outputs in the middle, as Freehand does per tool result


# ---------------------------------------------------------------- model client
def chat(model: str, messages: list, tools: list, retries: int = 4) -> dict:
    body = {"model": model, "messages": messages, "tools": tools, "provider": PROVIDER_POLICY,
            "usage": {"include": True}, "max_tokens": 4000}
    data = json.dumps(body).encode()
    key = os.environ["OPENROUTER_API_KEY"]
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(API_URL, data=data, headers={
            "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                d = json.load(r)
            if d.get("choices"):
                return d
            last = RuntimeError(f"no choices: {str(d.get('error'))[:200]}")
        except urllib.error.HTTPError as e:
            msg = e.read()[:300].decode("utf-8", "replace")
            last = RuntimeError(f"HTTP {e.code}: {msg}")
            if e.code not in (408, 429, 500, 502, 503, 504):
                break
        except Exception as e:  # network hiccup
            last = e
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"model call failed: {last}".replace(key, "[redacted]"))


# ---------------------------------------------------------------- sandbox
class Sandbox:
    """A throwaway bubblewrap sandbox for one run: no network, a clean environment, the task directory at /work.

    One long-lived "holder" process keeps the namespaces alive; each command is started inside them with nsenter, so
    a background job started by one command survives into the next, as in a real terminal session.
    Without bubblewrap it falls back to plain subprocesses in the task directory (still a clean environment).
    """

    ENV = {"PATH": "/usr/bin:/bin", "HOME": "/work", "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}

    def __init__(self, workdir: Path, session: Path | None = None, use_bwrap: bool = True):
        self.work, self.session = workdir, session
        self.holder = None
        self.pid = None
        if use_bwrap and shutil.which("bwrap") and shutil.which("nsenter"):
            argv = ["bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
                    "--symlink", "usr/lib64", "/lib64", "--ro-bind-try", "/etc/alternatives", "/etc/alternatives",
                    "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--bind", str(workdir), "/work"]
            if session:
                argv += ["--bind", str(session), "/session"]
            r, w = os.pipe()
            argv += ["--chdir", "/work", "--unshare-all", "--die-with-parent", "--clearenv", "--info-fd", str(w),
                     "sleep", "86400"]
            self.holder = subprocess.Popen(argv, pass_fds=[w], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                           stderr=subprocess.DEVNULL, start_new_session=True)
            os.close(w)
            buf = ""
            with os.fdopen(r) as f:  # bwrap prints a small JSON object (pretty-printed) with the host pid
                while True:
                    line = f.readline()
                    if not line:
                        raise RuntimeError("bubblewrap did not start")
                    buf += line
                    try:
                        self.pid = json.loads(buf)["child-pid"]
                        break
                    except json.JSONDecodeError:
                        continue
            self._wait_ready()

    def _wait_ready(self):
        """bwrap reports its pid before the mounts are in place; wait until a command can start inside."""
        for _ in range(100):
            r = subprocess.run(["nsenter", "--preserve-credentials", "-t", str(self.pid), "-U", "-m", "-p", "-n", "-i",
                                "-u", "/usr/bin/env", "true"], capture_output=True)
            if r.returncode == 0:
                return
            time.sleep(0.05)
        raise RuntimeError("sandbox did not become ready")

    def run(self, cmd: str, timeout: float) -> tuple[str, bool]:
        """Run a shell command. Returns (combined output, timed_out)."""
        env = ["env", "-i"] + [f"{k}={v}" for k, v in self.ENV.items()]
        if self.pid:
            argv = ["nsenter", "--preserve-credentials", "-t", str(self.pid), "-U", "-m", "-p", "-n", "-i", "-u"] \
                   + env + ["bash", "-c", "cd /work && " + cmd]
            kwargs = {}
        else:
            argv, kwargs = env + ["bash", "-c", cmd], {"cwd": self.work}
        with tempfile.TemporaryFile() as out:  # a file, not a pipe: a background job may keep it open
            p = subprocess.Popen(argv, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                 start_new_session=True, **kwargs)
            timed_out = False
            try:
                p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait()
            out.seek(0)
            return out.read().decode("utf-8", "replace"), timed_out

    def close(self):
        if self.holder:
            try:
                os.killpg(self.holder.pid, signal.SIGKILL)  # takes the whole namespace, background jobs included
            except ProcessLookupError:
                pass
            self.holder.wait()
            self.holder = self.pid = None


def middle_truncate(s: str, cap: int) -> str:
    if len(s) <= cap:
        return s
    half = cap // 2
    return s[:half] + f"\n[... {len(s) - cap} characters cut ...]\n" + s[-half:]


# ---------------------------------------------------------------- tool schemas
def _fn(name, desc, props, required):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": required}}}


MINIMAL_TOOLS = [_fn("bash", "Run a shell command. You choose its timeout.", {
    "command": {"type": "string"},
    "timeout_s": {"type": "number", "description": "Seconds to wait (default 120, max 300)."}}, ["command"])]

SCAFFOLD_TOOLS = [
    _fn("list_dir", "List a directory.", {"path": {"type": "string"}}, ["path"]),
    _fn("read_file", "Read lines of a file (output capped). offset is a 1-based line number.", {
        "path": {"type": "string"}, "offset": {"type": "integer"}, "limit": {"type": "integer"}}, ["path"]),
    _fn("search", "Grep for a pattern in a file or directory.", {
        "pattern": {"type": "string"}, "path": {"type": "string"}}, ["pattern", "path"]),
    _fn("write_file", "Write a file (replaces it).", {
        "path": {"type": "string"}, "content": {"type": "string"}}, ["path", "content"]),
    _fn("run_command", f"Run a shell command (fixed {SCAFFOLD_TIMEOUT_S}s timeout, output capped).", {
        "command": {"type": "string"}}, ["command"]),
]


def _safe(workdir: Path, rel: str) -> Path | None:
    rel = rel.lstrip("/")
    if rel == "work":
        rel = "."
    elif rel.startswith("work/"):
        rel = rel[len("work/"):]
    p = (workdir / rel).resolve()
    return p if workdir.resolve() in (p, *p.parents) else None


def exec_scaffold_tool(name: str, args: dict, workdir: Path, sb: Sandbox) -> str:
    try:
        if name == "list_dir":
            p = _safe(workdir, args.get("path", "."))
            if not p or not p.is_dir():
                return "error: not a directory"
            return "\n".join(sorted(x.name + ("/" if x.is_dir() else "") for x in p.iterdir()
                                    if not x.name.startswith(".")))
        if name == "read_file":
            p = _safe(workdir, args["path"])
            if not p or not p.is_file():
                return "error: no such file"
            lines = p.read_text(errors="replace").splitlines()
            off = max(int(args.get("offset") or 1) - 1, 0)  # offset is a 1-based line number, as printed
            lim = int(args.get("limit") or 2000)
            text = "\n".join(f"{i + 1}\t{l}" for i, l in enumerate(lines[off:off + lim], start=off))
            if len(text) > SCAFFOLD_READ_CAP:
                text = text[:SCAFFOLD_READ_CAP] + f"\n[output capped at {SCAFFOLD_READ_CAP} characters; use offset/limit]"
            return text or "(empty)"
        if name == "search":
            p = _safe(workdir, args.get("path", "."))
            if not p:
                return "error: bad path"
            out, _ = sb.run(f"grep -rn -m 50 -e {json.dumps(args['pattern'])} {json.dumps(str(p.relative_to(workdir.resolve())) or '.')}", 10)
            return middle_truncate(out, SCAFFOLD_OUTPUT_CAP) or "(no matches)"
        if name == "write_file":
            p = _safe(workdir, args["path"])
            if not p or p.name.startswith("test_"):
                return "error: refused (outside project or a test file)"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(args["content"])
            return f"wrote {len(args['content'])} characters to {args['path']}"
        if name == "run_command":
            out, timed_out = sb.run(args["command"], SCAFFOLD_TIMEOUT_S)
            out = middle_truncate(out, SCAFFOLD_OUTPUT_CAP)
            return out + (f"\n[command killed: exceeded the {SCAFFOLD_TIMEOUT_S}s timeout]" if timed_out else "")
        return f"error: unknown tool {name}"
    except Exception as e:  # malformed arguments from the model
        return f"error: {type(e).__name__}: {e}"


# ---------------------------------------------------------------- the loop
def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def run_agent(harness: str, model: str, task, sandbox: bool = True, chat_fn=chat) -> dict:
    """Run one task under one harness with one model. Returns a result record (see README for fields)."""
    assert harness in ("minimal", "scaffolded")
    t0 = time.time()
    work = Path(tempfile.mkdtemp(prefix="fh-work-"))
    session = Path(tempfile.mkdtemp(prefix="fh-session-"))
    state = task.setup(work) or {}
    sb = Sandbox(work, session, use_bwrap=sandbox)
    tpath = session / "transcript.json"
    transcript_path = "/session/transcript.json" if sb.pid else str(tpath)
    if harness == "minimal":
        system = (HERE / "prompts" / "freehand_prompt.md").read_text().replace("{transcript_path}", transcript_path)
        system = system.replace("{image_part}", "an image block")
        tools = MINIMAL_TOOLS
    else:
        system = (HERE / "prompts" / "scaffolded_prompt.md").read_text()
        tools = SCAFFOLD_TOOLS
    items: list[dict] = [{"role": "system", "content": system}, {"role": "user", "content": task.prompt}]
    steps, notes = [], []
    cost = 0.0
    in_tok = out_tok = ctx_tokens = 0
    calls = turns = edits = 0
    final = ""
    status = "max_turns"
    last_sha = ""
    saved_len = 0

    def save():
        nonlocal last_sha, saved_len
        raw = json.dumps({"items": items[1:]}, indent=1).encode()  # the prompt itself is not part of the file
        tpath.write_bytes(raw)
        last_sha, saved_len = _sha(raw), len(items)

    def adopt_edit():
        """If the model rewrote transcript.json during this turn, its version becomes the history; what this turn
        appended since the last save (its reply and the tool results) is kept on top."""
        nonlocal items, edits
        if _sha(tpath.read_bytes()) == last_sha:
            return
        try:
            new = json.loads(tpath.read_text())["items"]
            assert isinstance(new, list) and all(isinstance(m, dict) and "role" in m for m in new)
        except Exception as e:
            notes.append(f"transcript edit rejected: {type(e).__name__}")
            steps.append({"k": "note", "t": "transcript edit rejected (invalid file); previous history kept"})
            return
        items = [items[0]] + new + items[saved_len:]
        edits += 1
        steps.append({"k": "edit", "t": "model edited its history (transcript.json)"})

    if harness == "minimal":
        save()
    try:
        while turns < MAX_TURNS and cost < COST_CAP_USD:
            turns += 1
            d = chat_fn(model, items, tools)
            u = d.get("usage") or {}
            cost += float(u.get("cost") or 0)
            in_tok += int(u.get("prompt_tokens") or 0)
            out_tok += int(u.get("completion_tokens") or 0)
            ctx_tokens = int(u.get("prompt_tokens") or 0)
            choice = d["choices"][0]
            finish_reason = choice.get("finish_reason")
            msg = choice["message"]
            keep = {k: v for k, v in msg.items() if v not in (None, "", []) and k in
                    ("role", "content", "tool_calls", "reasoning_details")}
            keep["role"] = "assistant"
            items.append(keep)
            tcs = msg.get("tool_calls") or []
            if msg.get("content"):
                steps.append({"k": "say", "t": msg["content"][:600], "cost": round(cost, 5), "tok": in_tok + out_tok})
            if not tcs:
                final = msg.get("content") or ""
                if finish_reason == "length":
                    status = "truncated"
                    notes.append(f"turn {turns} truncated at max_tokens (finish_reason=length)")
                else:
                    status = "done"
                break
            for i, tc in enumerate(tcs):
                calls += 1
                name = tc["function"]["name"]
                try:
                    args = json.loads(tc["function"].get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = {}
                if harness == "minimal":
                    timeout = min(max(float(args.get("timeout_s") or 120), 1), 300)
                    out, to = sb.run(str(args.get("command", "")), timeout)
                    out = middle_truncate(out, OUT_CAP) + (f"\n[killed after {timeout:g}s]" if to else "")
                    meter = (f"\n[turn {turns} | context {ctx_tokens} tokens | used {in_tok + out_tok} tokens, "
                             f"${cost:.4f} | {time.time() - t0:.0f}s elapsed]")
                    result = out + meter
                    shown = args.get("command", "")
                else:
                    result = exec_scaffold_tool(name, args, work, sb)
                    if turns % 3 == 0 and i == len(tcs) - 1:
                        result += ("\n[reminder: follow the workflow: plan, explore, act, verify, report. "
                                   "Update your plan if it changed.]")
                    shown = f"{name} {json.dumps(args)[:300]}"
                items.append({"role": "tool", "tool_call_id": tc["id"], "content": result})
                steps.append({"k": "tool", "t": shown[:400], "out": result[:500], "cost": round(cost, 5),
                              "tok": in_tok + out_tok})
            if harness == "scaffolded" and ctx_tokens > SCAFFOLD_COMPACT_AT_TOKENS:
                tool_idx = [j for j, m in enumerate(items) if m["role"] == "tool"]
                compacted = 0
                for j in tool_idx[:-2]:
                    if not items[j]["content"].startswith("[compacted"):
                        items[j]["content"] = "[compacted: older tool output removed to save context]"
                        compacted += 1
                if compacted:
                    steps.append({"k": "note", "t": f"auto-compaction at {ctx_tokens} tokens ({compacted} tool outputs)"})
            if harness == "minimal":
                adopt_edit()
                save()
        else:
            status = "cost_cap" if cost >= COST_CAP_USD else "max_turns"
        ok, why = task.verify(work, final, state)
    except Exception as e:
        status = "error"
        ok, why = False, f"{type(e).__name__}: {str(e)[:200]}"
    finally:
        sb.close()
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(session, ignore_errors=True)
    return {"harness": harness, "model": model, "task": task.id, "success": bool(ok), "why": why, "status": status,
            "turns": turns, "tool_calls": calls, "context_edits": edits, "input_tokens": in_tok,
            "output_tokens": out_tok, "cost_usd": round(cost, 6), "seconds": round(time.time() - t0, 1),
            "final": final[:500], "steps": steps, "notes": notes}
