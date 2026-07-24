from src.config import load_config

ENV_KEYS = [
    "POSTGRES_URL", "OLLAMA_BASE_URL", "LLM_MODEL", "EMBED_MODEL",
    "COLLECTION_NAME", "CHUNK_SIZE", "CHUNK_OVERLAP", "TOP_K",
]


def test_load_config_defaults(monkeypatch):
    for k in ENV_KEYS:
        monkeypatch.delenv(k, raising=False)
    cfg = load_config(load_env=False)
    assert cfg.llm_model == "qwen2.5:7b"
    assert cfg.embed_model == "bge-m3"
    assert cfg.chunk_size == 1000
    assert cfg.chunk_overlap == 150
    assert cfg.top_k == 5


def test_load_config_env_override(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "qwen2.5:3b")
    monkeypatch.setenv("TOP_K", "8")
    cfg = load_config(load_env=False)
    assert cfg.llm_model == "qwen2.5:3b"
    assert cfg.top_k == 8  # 문자열이 int로 파싱되어야 함
