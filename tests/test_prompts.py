from langchain_core.documents import Document
from src.prompts import format_docs, RAG_PROMPT, SYSTEM_PROMPT


def test_format_docs_includes_source_and_content():
    docs = [Document(page_content="본문A", metadata={"source": "croms.docx"})]
    out = format_docs(docs)
    assert "croms.docx" in out
    assert "본문A" in out


def test_format_docs_handles_missing_source():
    docs = [Document(page_content="본문B", metadata={})]
    out = format_docs(docs)
    assert "알 수 없음" in out


def test_format_docs_labels_doc_type():
    docs = [
        Document(page_content="c", metadata={"source": "croms.docx", "doc_type": "croms"}),
        Document(page_content="s", metadata={"source": "VDA5050_EN.md", "doc_type": "standard"}),
    ]
    out = format_docs(docs)
    assert "CROMS 내부문서" in out
    assert "VDA5050 표준" in out


def test_system_prompt_enforces_grounding():
    # 환각 방지 문구가 시스템 프롬프트에 반드시 포함
    assert "찾을 수 없습니다" in SYSTEM_PROMPT


def test_rag_prompt_has_required_variables():
    assert set(RAG_PROMPT.input_variables) == {"context", "question"}
