import pytest
from src.config import load_config
from src.chain import build_answer_chain


@pytest.mark.integration
def test_answer_chain_runs():
    """LLM이 실제로 답변 문자열을 반환하는지 (Ollama 필요)."""
    config = load_config()
    chain = build_answer_chain(config)
    out = chain.invoke(
        {"context": "[1] (출처: t.docx)\nCROMS는 로봇 관제 시스템이다.", "question": "CROMS가 뭐야?"}
    )
    assert isinstance(out, str) and len(out) > 0
