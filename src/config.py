import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    postgres_url: str
    ollama_base_url: str
    llm_model: str
    embed_model: str
    collection_name: str
    chunk_size: int
    chunk_overlap: int
    top_k: int
    top_k_croms: int
    top_k_standard: int


def load_config(load_env: bool = True) -> Config:
    """환경변수에서 설정을 로딩한다. 테스트에서는 load_env=False로 .env 무시."""
    if load_env:
        load_dotenv(override=False)
    return Config(
        postgres_url=os.getenv(
            "POSTGRES_URL",
            "postgresql+psycopg://croms:croms@localhost:5432/croms",
        ),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        llm_model=os.getenv("LLM_MODEL", "qwen2.5:7b"),
        embed_model=os.getenv("EMBED_MODEL", "bge-m3"),
        collection_name=os.getenv("COLLECTION_NAME", "croms_docs"),
        chunk_size=int(os.getenv("CHUNK_SIZE", "500")),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "100")),
        top_k=int(os.getenv("TOP_K", "5")),
        top_k_croms=int(os.getenv("TOP_K_CROMS", "8")),
        top_k_standard=int(os.getenv("TOP_K_STANDARD", "3")),
    )
