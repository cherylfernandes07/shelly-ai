from shell.tracing import langfuse_host, DEFAULT_LANGFUSE_HOST


def test_base_url_wins(monkeypatch):
    monkeypatch.setenv("LANGFUSE_BASE_URL", "https://us.cloud.langfuse.com")
    monkeypatch.setenv("LANGFUSE_HOST", "https://other.example.com")
    assert langfuse_host() == "https://us.cloud.langfuse.com"


def test_falls_back_to_host(monkeypatch):
    monkeypatch.delenv("LANGFUSE_BASE_URL", raising=False)
    monkeypatch.setenv("LANGFUSE_HOST", "https://us.cloud.langfuse.com")
    assert langfuse_host() == "https://us.cloud.langfuse.com"


def test_default_when_unset(monkeypatch):
    monkeypatch.delenv("LANGFUSE_BASE_URL", raising=False)
    monkeypatch.delenv("LANGFUSE_HOST", raising=False)
    assert langfuse_host() == DEFAULT_LANGFUSE_HOST
