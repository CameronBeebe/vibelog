"""Shared helpers: cached Jev (TypeSafe System One) and OpenRouter clients.

Keys come from the environment only (TYPESAFE_API_KEY, OPENROUTER_API_KEY) and are never logged.
Every call is cached on disk (.cache/*.jsonl) keyed by a hash of the request, so re-runs are free.
"""
import hashlib, json, os, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.environ.get("EVALOPT_CACHE", os.path.join(HERE, ".cache"))
os.makedirs(CACHE_DIR, exist_ok=True)

JEV_URL = "https://api.typesafe.ai/v1/systemone"
JEV_MODEL = "jev-latest"          # alias; the resolved id is stored with every cached answer
# Cheap generator/optimizer. Reached through OpenRouter with data_collection=deny so providers
# that train on prompts are excluded. gpt-5.4-nano rejects a temperature field, so llm() omits it.
LLM_MODEL = "openai/gpt-5.4-nano"

_lock = threading.Lock()
STATS = {"jev_calls": 0, "jev_input_tokens": 0, "llm_calls": 0, "llm_cost_usd": 0.0, "jev_models": set()}


def _h(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:24]


class Cache:
    def __init__(self, name):
        self.path = os.path.join(CACHE_DIR, name + ".jsonl")
        self.data = {}
        if os.path.exists(self.path):
            for line in open(self.path):
                try:
                    r = json.loads(line)
                    self.data[r["k"]] = r["v"]
                except Exception:
                    pass

    def get(self, k):
        return self.data.get(k)

    def put(self, k, v):
        with _lock:
            self.data[k] = v
            with open(self.path, "a") as f:
                f.write(json.dumps({"k": k, "v": v}) + "\n")


def _post(url, body, key, retries=6):
    delay = 1.0
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        try:
            return json.load(urllib.request.urlopen(req, timeout=120))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 529) and attempt < retries:
                ra = e.headers.get("Retry-After")
                time.sleep(float(ra) if ra and ra.replace(".", "").isdigit() else delay)
                delay *= 2
                continue
            raise RuntimeError(f"HTTP {e.code} from {url.split('/')[2]}")  # never echo the body or headers
        except (urllib.error.URLError, TimeoutError):
            if attempt < retries:
                time.sleep(delay); delay *= 2; continue
            raise


_jev_cache = Cache("jev")


def jev_checks(answer: str, checks: list[str]) -> list[float]:
    """P(yes) for each check statement on one answer. One request per answer; cached per (answer, check)."""
    out, todo = {}, []
    for c in checks:
        v = _jev_cache.get(_h([answer, c]))
        if v is None:
            todo.append(c)
        else:
            out[c] = v["p"]
    if todo:
        qs = {}
        for i, c in enumerate(todo):
            qs[f"q{i}"] = {
                "type": "noul",
                "instructions": f"Check: {c}\nDoes this check hold for the answer in the state?",
                "criteria": {
                    "true": "The check clearly holds for the answer.",
                    "false": "The check does not hold, or holds only barely or ambiguously.",
                },
            }
        r = _post(JEV_URL, {"model": JEV_MODEL, "state": {"answer": answer}, "questions": qs},
                  os.environ["TYPESAFE_API_KEY"])
        with _lock:
            STATS["jev_calls"] += 1
            STATS["jev_input_tokens"] += r.get("usage", {}).get("input_tokens", 0)
            STATS["jev_models"].add(r.get("model"))
        for i, c in enumerate(todo):
            p = float(r["answers"][f"q{i}"]["noul"])
            _jev_cache.put(_h([answer, c]), {"p": p, "model": r.get("model")})
            out[c] = p
    return [out[c] for c in checks]


_llm_cache = Cache("llm")


def llm(prompt: str, system: str = "", temperature: float = 0.7, max_tokens: int = 1500, tag: str = "") -> str:
    k = _h([LLM_MODEL, system, prompt, temperature, tag])
    v = _llm_cache.get(k)
    if v is not None:
        return v
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    # openai/gpt-5.4-nano on OpenRouter does not accept temperature; keep the argument for callers/cache keys only.
    r = _post("https://openrouter.ai/api/v1/chat/completions",
              {"model": LLM_MODEL, "messages": msgs, "max_tokens": max_tokens,
               "provider": {"data_collection": "deny"}}, os.environ["OPENROUTER_API_KEY"])
    text = (r["choices"][0]["message"].get("content") or "").strip()
    if not text:  # empty completion (rare): retry once with a different cache tag
        if tag.endswith("#retry"):
            raise RuntimeError("empty completion twice")
        text = llm(prompt, system, temperature, max_tokens, tag + "#retry")
        _llm_cache.put(k, text)
        return text
    with _lock:
        STATS["llm_calls"] += 1
        STATS["llm_cost_usd"] += float(r.get("usage", {}).get("cost", 0) or 0)
    _llm_cache.put(k, text)
    return text


def pmap(fn, items, workers=16):
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(fn, items))


def jev_cost_usd():
    return STATS["jev_input_tokens"] * 0.042 / 1e6
