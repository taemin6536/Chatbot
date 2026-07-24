from src.health import to_psycopg_dsn, model_installed, missing_models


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


def test_model_installed_exact_tag_required():
    installed = ["qwen2.5:7b", "bge-m3:latest"]
    assert model_installed("qwen2.5:7b", installed)
    # 잘못된 태그(3b vs 7b)는 감지되어야 함 — 스펙 §3 정확한 태그 일치
    assert not model_installed("qwen2.5:3b", installed)


def test_model_installed_bare_name_allows_latest():
    assert model_installed("bge-m3", ["bge-m3:latest"])
    assert model_installed("bge-m3", ["bge-m3"])
    assert not model_installed("bge-m3", ["qwen2.5:7b"])


def test_missing_models_reports_only_absent():
    installed = ["qwen2.5:7b", "bge-m3:latest"]
    assert missing_models(["qwen2.5:7b", "bge-m3"], installed) == set()
    assert missing_models(["qwen2.5:3b", "bge-m3"], installed) == {"qwen2.5:3b"}
