from src.health import to_psycopg_dsn


def test_to_psycopg_dsn_strips_sqlalchemy_driver():
    url = "postgresql+psycopg://croms:croms@localhost:5432/croms"
    assert to_psycopg_dsn(url) == "postgresql://croms:croms@localhost:5432/croms"


def test_to_psycopg_dsn_passthrough_when_plain():
    url = "postgresql://u:p@host:5432/db"
    assert to_psycopg_dsn(url) == url


def test_to_psycopg_dsn_preserves_other_drivers():
    # 스킴 접두사만 정확히 매칭 — psycopg2를 psycopg로 오변환하면 안 됨
    url = "postgresql+psycopg2://u:p@host:5432/db"
    assert to_psycopg_dsn(url) == url
