from src.config import load_config

ENV_KEYS = [
    "POSTGRES_URL", "OLLAMA_BASE_URL", "LLM_MODEL", "EMBED_MODEL",
    "COLLECTION_NAME", "CHUNK_SIZE", "CHUNK_OVERLAP", "TOP_K",
    "TOP_K_CROMS", "TOP_K_STANDARD",
]


def test_load_config_defaults(monkeypatch):
    for k in ENV_KEYS:
        monkeypatch.delenv(k, raising=False)
    cfg = load_config(load_env=False)
    assert cfg.llm_model == "qwen2.5:7b"
    assert cfg.embed_model == "bge-m3"
    assert cfg.chunk_size == 500
    assert cfg.chunk_overlap == 100
    assert cfg.top_k == 5
    assert cfg.top_k_croms == 8
    assert cfg.top_k_standard == 3


def test_load_config_env_override(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "qwen2.5:3b")
    monkeypatch.setenv("TOP_K", "8")
    monkeypatch.setenv("TOP_K_CROMS", "6")
    monkeypatch.setenv("TOP_K_STANDARD", "2")
    cfg = load_config(load_env=False)
    assert cfg.llm_model == "qwen2.5:3b"
    assert cfg.top_k == 8  # 문자열이 int로 파싱되어야 함
    assert cfg.top_k_croms == 6
    assert cfg.top_k_standard == 2
