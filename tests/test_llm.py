import asyncio
from types import SimpleNamespace

import shell.llm as llm


def _fake_response(text="ok"):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])


def test_temperature_omitted_by_default(monkeypatch):
    seen = {}

    def fake_completion(**kwargs):
        seen.update(kwargs)
        return _fake_response()

    monkeypatch.setattr(llm, "completion", fake_completion)
    assert llm.llm_call([{"role": "user", "content": "hi"}]) == "ok"
    assert "temperature" not in seen


def test_temperature_sent_when_set(monkeypatch):
    seen = {}

    async def fake_acompletion(**kwargs):
        seen.update(kwargs)
        return _fake_response()

    monkeypatch.setattr(llm, "acompletion", fake_acompletion)
    asyncio.run(llm.llm_call_async([{"role": "user", "content": "hi"}], temperature=0.2))
    assert seen["temperature"] == 0.2
