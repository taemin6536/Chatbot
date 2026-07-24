import json
import urllib.request

import psycopg


def to_psycopg_dsn(postgres_url: str) -> str:
    """SQLAlchemy식 URL(postgresql+psycopg://)을 psycopg가 받는 형식으로 변환."""
    return postgres_url.replace("+psycopg", "", 1)


def check_ollama(config):
    """(ok, 설치된 모델명 리스트 또는 에러메시지) 반환."""
    try:
        with urllib.request.urlopen(
            f"{config.ollama_base_url}/api/tags", timeout=3
        ) as resp:
            data = json.loads(resp.read())
        names = [m.get("name", "") for m in data.get("models", [])]
        return True, names
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def check_db(config):
    """(ok, None 또는 에러메시지) 반환."""
    try:
        with psycopg.connect(to_psycopg_dsn(config.postgres_url), connect_timeout=3):
            return True, None
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)
