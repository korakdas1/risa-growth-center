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
    """Replays a script: each create() returns the next step. A step is {"tools": [(name, args)...]} or {"text": "..."}."""
    script, seen = [], []

    def __init__(self, *a, **k):
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self.create))

    def create(self, **kw):
        FakeOpenAI.seen.append(kw["messages"])
        step = FakeOpenAI.script.pop(0)
        calls = [types.SimpleNamespace(id=f"call{i}", function=types.SimpleNamespace(name=n, arguments=json.dumps(a)))
                 for i, (n, a) in enumerate(step.get("tools", []))] or None
        msg = types.SimpleNamespace(content=step.get("text"), tool_calls=calls)
        usage = types.SimpleNamespace(prompt_tokens=100, completion_tokens=20, completion_tokens_details=None, prompt_tokens_details=None)
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)], usage=usage)


@pytest.fixture
def fake(monkeypatch):
    import openai
    monkeypatch.setattr(openai, "OpenAI", FakeOpenAI)
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    FakeOpenAI.seen = []
    FakeOpenAI.script = []
    return FakeOpenAI
