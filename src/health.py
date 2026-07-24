import json
import urllib.request

import psycopg

from src.config import Config

_SQLALCHEMY_SCHEME = "postgresql+psycopg://"


def to_psycopg_dsn(postgres_url: str) -> str:
    """SQLAlchemy식 URL(postgresql+psycopg://)을 psycopg가 받는 형식으로 변환.

    스킴 접두사만 정확히 매칭하므로 postgresql+psycopg2:// 같은 다른 드라이버는 건드리지 않는다.
    """
    if postgres_url.startswith(_SQLALCHEMY_SCHEME):
        return "postgresql://" + postgres_url[len(_SQLALCHEMY_SCHEME):]
    return postgres_url


def check_ollama(config: Config):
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


def check_db(config: Config):
    """(ok, None 또는 에러메시지) 반환."""
    try:
        with psycopg.connect(to_psycopg_dsn(config.postgres_url), connect_timeout=3):
            return True, None
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)
