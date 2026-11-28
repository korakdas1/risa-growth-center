"""Shared test setup. Runs before any app module is imported, so every test file uses the same scratch data directory
and none can reach the real OpenAI API (the key is forced empty; load_dotenv never overrides an existing variable)."""
import json
import os
import sys
import tempfile
import types

import pytest

TMP = tempfile.mkdtemp(prefix="gc-tests-")
os.environ["GC_DATA_DIR"] = TMP
os.environ["GC_DB_PATH"] = os.path.join(TMP, "t.db")
os.environ["GC_ORIGINAL_XLSX"] = os.path.join(TMP, "orig.xlsx")
os.environ["GC_ISOLATE"] = "0"  # single shared database unless a test turns isolation on
os.environ["OPENAI_API_KEY"] = ""
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
SEED = os.path.join(HERE, "..", "seed", "Attendee Dataset.xlsx")


def strict(resp):
    """Parse a response as strict JSON: NaN / Infinity are failures, not values."""
    def bad(c):
        raise AssertionError(f"non-JSON constant {c} in {resp.request.url}")
    return json.loads(resp.text, parse_constant=bad)


class FakeOpenAI:
    """Replays a script through the Responses API shape: each create() returns the next step,
    {"tools": [(name, args)...]} or {"text": "..."}. `seen` keeps a normalised copy of every request:
    the instructions as a system message, and function outputs as role "tool" with "content"."""
    script, seen, calls = [], [], 0

    def __init__(self, *a, **k):
        self.responses = types.SimpleNamespace(create=self.create)

    def create(self, **kw):
        norm = [{"role": "system", "content": kw["instructions"]}]
        for it in kw["input"]:
            if it.get("type") == "function_call_output":
                norm.append({"role": "tool", "content": it["output"]})
            elif it.get("type") == "function_call":
                norm.append({"role": "assistant", "content": "", "tool_call": it["name"]})
            elif "role" in it:
                norm.append({"role": it["role"], "content": it.get("content")})
        FakeOpenAI.seen.append(norm)
        step = FakeOpenAI.script.pop(0)
        out = []
        for n, a in step.get("tools", []):
            FakeOpenAI.calls += 1
            out.append({"type": "function_call", "call_id": f"call{FakeOpenAI.calls}", "name": n, "arguments": json.dumps(a)})
        if step.get("text"):
            out.append({"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": step["text"]}]})
        usage = types.SimpleNamespace(input_tokens=100, output_tokens=20, input_tokens_details=None, output_tokens_details=None)
        return types.SimpleNamespace(output=out, output_text=step.get("text") or "", usage=usage)


@pytest.fixture
def fake(monkeypatch):
    import openai
    monkeypatch.setattr(openai, "OpenAI", FakeOpenAI)
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    FakeOpenAI.seen = []
    FakeOpenAI.script = []
    return FakeOpenAI
